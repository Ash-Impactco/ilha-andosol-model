#!/bin/sh
# Deploy site/ to the private Vercel project "ilha-andosol-model" and check the login wall.
# Since DECISIONS D25 the owner makes the deployments: run this only when the owner asks for it. A deployment made
# from the repository itself (an import from GitHub, a push) does not use this script; see tools/vercel_build.sh.
# Since D29 the hosted site is open to anyone and is published by a push. This script fits only a hosting project
# whose login wall is on: it removes a deployment that is served without a login.
#
#   tools/deploy_site.sh --first    one time only, before anything else. Vercel makes a project's FIRST deployment
#                                   its production deployment, so this mode deploys one empty placeholder page
#                                   (never site/) as that deployment and checks that every address of it asks
#                                   for a login. It uploads nothing else.
#   tools/deploy_site.sh            deploy site/ as a new preview deployment and check it (after every rerun)
#
# Never a custom domain, never the site as a production deployment, never the option --verify (it creates a secret
# that lets requests through the login wall). After a deployment, every address it answers on and every address of
# the project is requested without cookies:
#   HTTP 401, or a redirect to vercel.com    the login wall. Good.
#   HTTP 2xx                                  content was served without a login: the deployment is removed at once.
#   anything else, three times in a row       no proof either way: nothing is removed, the script stops and says so.
# Success is reported only when every address showed the login wall. The checks before an upload (non-disclosure
# scan and site tests) must pass with no test skipped: a skipped scan is not a pass.
#
# What is uploaded is always a copy placed in a temporary folder outside this repository. Inside a git repository
# the hosting tool attaches the last commit's author to the deployment, and on the owner's plan Vercel blocks a
# deployment whose commit author is not the account's owner (TEAM_ACCESS_REQUIRED). Commits made before
# DECISIONS D27 carry a neutral author, so an upload from site/ itself was blocked then. A blocked deployment serves nothing.
#
# KEEP_LOG=1 keeps the hosting tool's raw answers of a successful run (they are always kept when a run fails).
# VERCEL_BIN names the hosting tool if it is not to be fetched with npx.
set -eu
cd "$(dirname "$0")/.."
PROJECT="ilha-andosol-model"
VERCEL="${VERCEL_BIN:-npx --yes vercel}"
PY=.venv/bin/python
MODE="${1:-}"
case "$MODE" in
  "" | --first) ;;
  *) echo "usage: tools/deploy_site.sh [--first]" >&2; exit 2 ;;
esac

[ -f site/index.html ] || { echo "site/ is not built: run .venv/bin/python run_all.py site" >&2; exit 1; }
[ -f site/.vercel/project.json ] || { echo "site/ is not linked to the Vercel project $PROJECT (see README, The site and its hosting)" >&2; exit 1; }
set -- $($PY -c 'import json; d = json.load(open("site/.vercel/project.json")); print(d["projectId"], d["orgId"], d.get("projectName", "-"))')
[ "$#" -eq 3 ] || { echo "site/.vercel/project.json cannot be read; refusing to deploy" >&2; exit 1; }
PID=$1; TEAM=$2
[ "$3" = "$PROJECT" ] || { echo "site/.vercel/project.json does not name the project $PROJECT; refusing to deploy" >&2; exit 1; }
rm -f site/.env*

# Before anything leaves this machine: the non-disclosure scan and the site checks, none of them skipped.
T=$($PY -m pytest -q -p no:cacheprovider -rs tests/test_nda.py tests/test_site.py 2>&1) || {
  printf '%s\n' "$T" | tail -15 >&2; echo "The checks failed. Nothing was uploaded." >&2; exit 1; }
case "$T" in
  *skipped*) printf '%s\n' "$T" | tail -15 >&2; echo "A check was skipped, which is not a pass. Nothing was uploaded." >&2; exit 1 ;;
esac
echo "checks before the upload: $(printf '%s\n' "$T" | tail -1)"

LOG=$(mktemp -d)
STAGE=""
clean() {       # remove a folder this script made with mktemp, and nothing else
  case "${1:-}" in
    */tmp.?*) rm -rf "$1" ;;
  esac
}
finish() {
  rc=$?
  clean "$STAGE"
  rm -f site/.env*
  if [ "$rc" -ne 0 ] || [ -n "${KEEP_LOG:-}" ]; then echo "raw answers of the hosting tool: $LOG" >&2; else clean "$LOG"; fi
}
trap finish EXIT

stage() {       # make the temporary upload folder, outside this repository, already linked to the project
  STAGE=$(mktemp -d)
  if git -C "$STAGE" rev-parse --show-toplevel >/dev/null 2>&1; then
    echo "The temporary folder $STAGE is inside a git repository; the upload would be blocked. Nothing was uploaded." >&2; exit 1
  fi
  mkdir -p "$STAGE/.vercel"
  cp site/.vercel/project.json "$STAGE/.vercel/project.json"
}

deploy() {   # $1 folder, the rest goes to `vercel deploy`; prints the new deployment's own address
  dir=$1; shift
  if (cd "$dir" && $VERCEL deploy --yes "$@") >"$LOG/deploy.out" 2>"$LOG/deploy.err"; then
    grep -Eo 'https://[A-Za-z0-9.-]+\.vercel\.app' "$LOG/deploy.out" | head -1
  else
    echo "The hosting tool refused or failed. Its answer:" >&2
    cat "$LOG/deploy.out" "$LOG/deploy.err" >&2
    return 1
  fi
}

addresses() {   # every *.vercel.app address of the deployment $1 and of the project, one per line
  (cd site && $VERCEL inspect "$1" --json) >"$LOG/inspect.json" 2>"$LOG/inspect.err" || return 1
  (cd site && $VERCEL api "/v9/projects/$PID/domains?teamId=$TEAM") >"$LOG/domains.json" 2>"$LOG/domains.err" || return 1
  cat "$LOG/inspect.json" "$LOG/inspect.err" "$LOG/domains.json" |
    grep -Eo '[A-Za-z0-9][A-Za-z0-9.-]*\.vercel\.app' | sort -u | sed 's#^#https://#'
}

target() {      # "production", or "preview" or "null", as the hosting tool reported it for the deployment last listed
  grep -Eo '"target"[[:space:]]*:[[:space:]]*("[a-z]+"|null)' "$LOG/inspect.json" | head -1 | sed -E 's/.*:[[:space:]]*//; s/"//g'
}

walled() {      # 0 login wall, 1 content served without a login, 2 no proof either way after three tries
  n=0
  while :; do
    out=$(curl -s -o /dev/null -w "%{http_code} %{redirect_url}" --max-time 30 "$1" || true)
    code=${out%% *}; loc=${out#* }
    case "$code" in
      401) echo "  wall  HTTP 401  $1"; return 0 ;;
      2??) echo "  OPEN  HTTP $code  $1" >&2; return 1 ;;
      301 | 302 | 303 | 307 | 308)
        case "$loc" in https://vercel.com/*) echo "  wall  HTTP $code to vercel.com  $1"; return 0 ;; esac ;;
    esac
    n=$((n + 1))
    [ "$n" -lt 3 ] || { echo "  ????  HTTP $code $loc  $1" >&2; return 2; }
    sleep 5
  done
}

check() {       # $1 the deployment's own address, then the paths to request on it; other addresses are requested at /
  own=$1; shift; open=0; unsure=0
  for path in "$@"; do
    rc=0; walled "$own$path" || rc=$?
    [ "$rc" -ne 1 ] || open=1
    [ "$rc" -ne 2 ] || unsure=1
  done
  for a in $ADDRESSES; do
    [ "$a" != "$own" ] || continue
    rc=0; walled "$a/" || rc=$?
    [ "$rc" -ne 1 ] || open=1
    [ "$rc" -ne 2 ] || unsure=1
  done
  [ "$open" -eq 0 ] || return 1
  [ "$unsure" -eq 0 ] || return 2
  return 0
}

remove() {
  echo "Content was served without the login wall. Removing the deployment $1." >&2
  (cd site && $VERCEL remove "$1" --yes) || echo "It could not be removed: remove $1 by hand in the Vercel dashboard NOW." >&2
}

verify() {      # $1 label, $2 the deployment's own address, $3 production or preview, then the paths to request
  label=$1; own=$2; kind=$3; shift 3
  tries=0; others=0
  while :; do
    ADDRESSES=$(addresses "$own") || { echo "The addresses of $own could not be listed, so the login wall is unproven. Nothing was removed." >&2; exit 3; }
    others=$(printf '%s\n' "$ADDRESSES" | grep -v -x -F "$own" | grep -c . || true)
    { [ "$kind" = production ] && [ "$others" -eq 0 ]; } || break
    tries=$((tries + 1))
    [ "$tries" -lt 6 ] || break
    sleep 5
  done
  t=$(target)
  echo "$label (reported as: ${t:-not reported}) and the project answer on:"
  printf '%s\n' "$ADDRESSES" | sed 's/^/  /'
  if [ "$kind" = preview ] && [ "$t" = production ]; then
    echo "The site was made a production deployment, which this script must never do. Check the project in the dashboard." >&2; exit 4
  fi
  if [ "$kind" = production ] && [ "$others" -eq 0 ]; then
    echo "No address besides the deployment's own was listed, so the wall on the production address is unproven. Nothing was removed." >&2; exit 3
  fi
  rc=0; check "$own" "$@" || rc=$?
  case "$rc" in
    0) ;;
    1) remove "$own"; exit 1 ;;
    *) echo "At least one address gave neither the login wall nor content, so the wall is unproven. Nothing was removed; look at the lines marked ???? above." >&2; exit 3 ;;
  esac
}

if [ "$MODE" = "--first" ]; then
  stage
  printf '<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow, noarchive"><title>Private</title></head><body><p>Private.</p></body></html>\n' > "$STAGE/index.html"
  printf 'User-agent: *\nDisallow: /\n' > "$STAGE/robots.txt"
  printf '{"headers":[{"source":"/(.*)","headers":[{"key":"X-Robots-Tag","value":"noindex, nofollow, noarchive"}]}]}\n' > "$STAGE/vercel.json"
  P=$(deploy "$STAGE" --prod) || { echo "The placeholder was not deployed. Nothing else was uploaded." >&2; exit 1; }
  [ -n "$P" ] || { cat "$LOG/deploy.out" "$LOG/deploy.err" >&2; echo "The placeholder deployment returned no address. Nothing else was uploaded." >&2; exit 1; }
  echo "placeholder (production, one empty page): $P"
  verify "The placeholder" "$P" production /
  echo "Every address of the placeholder asked for a Vercel login. The site is deployed with: tools/deploy_site.sh"
  exit 0
fi

stage
cp -R site/. "$STAGE"/
rm -f "$STAGE"/.env*
n_site=$(find site -type f -not -path 'site/.vercel/*' | wc -l | tr -d ' ')
n_copy=$(find "$STAGE" -type f -not -path "$STAGE/.vercel/*" | wc -l | tr -d ' ')
[ "$n_site" = "$n_copy" ] || { echo "The copy for the upload has $n_copy files, site/ has $n_site. Nothing was uploaded." >&2; exit 1; }
echo "uploading a copy of site/ ($n_copy files) from outside the repository"
URL=$(deploy "$STAGE" --environment preview) || { echo "The site was not deployed; the hosting tool's answer is above. (A project's very first deployment needs: tools/deploy_site.sh --first.)" >&2; exit 1; }
[ -n "$URL" ] || { cat "$LOG/deploy.out" "$LOG/deploy.err" >&2; echo "The deployment returned no address." >&2; exit 1; }
echo "deployed (preview): $URL"
verify "The preview" "$URL" preview / /guide.html /explorer.html /report.html /data/results.json /robots.txt
echo "Every address above asked for a Vercel login. Preview address: $URL"
