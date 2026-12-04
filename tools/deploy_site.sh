#!/bin/sh
# Deploy site/ to the private Vercel project "ilha-andosol-model" and check the login wall.
#
#   tools/deploy_site.sh            redeploy site/ as a preview deployment (the normal case, after every rerun)
#   tools/deploy_site.sh --first    one time only. Vercel assigns a project's FIRST deployment to production, so this
#                                   mode first deploys an empty placeholder page (never site/) as that production
#                                   deployment, checks that every address of it asks for a login, and only then
#                                   deploys site/ as a preview.
#
# Never a custom domain, never a promotion of the site to production. Every address is requested without cookies
# afterwards; if one answers without the Vercel login wall, that deployment is removed again and the script fails.
#
# Status on 4 December 2026: NOT YET RUN end to end. The first deployment waits for the owner's approval
# (REVIEW.md, "Steps 4 and 5"; DECISIONS.md, D23). Read the output of the first run with care.
set -eu
cd "$(dirname "$0")/.."
PROJECT="ilha-andosol-model"
VERCEL="${VERCEL_BIN:-npx --yes vercel}"
MODE="${1:-}"

[ -f site/index.html ] || { echo "site/ is not built: run .venv/bin/python run_all.py site" >&2; exit 1; }
[ -f site/.vercel/project.json ] || { echo "site/ is not linked to the Vercel project $PROJECT (see README, Private site)" >&2; exit 1; }
grep -q "\"projectName\"[[:space:]]*:[[:space:]]*\"$PROJECT\"" site/.vercel/project.json || {
  echo "site/.vercel/project.json does not name the project $PROJECT; refusing to deploy" >&2; exit 1; }
rm -f site/.env*

# the folder must pass the non-disclosure scan and the site checks before anything leaves this machine
.venv/bin/python -m pytest -q tests/test_nda.py tests/test_site.py

walled() {   # 0 if the address shows the login wall (HTTP 401, or a redirect to vercel.com), 1 otherwise
  out=$(curl -s -o /dev/null -w "%{http_code} %{redirect_url}" --max-time 30 "$1")
  code=${out%% *}; loc=${out#* }
  echo "  without login  $1  ->  HTTP $code $loc"
  case "$code" in
    401) return 0 ;;
    301|302|303|307|308) case "$loc" in https://vercel.com/*) return 0 ;; *) return 1 ;; esac ;;
    *) return 1 ;;
  esac
}

deploy() {   # $1 folder, the rest goes to `vercel deploy`; prints the deployment address
  dir=$1; shift
  (cd "$dir" && $VERCEL deploy --yes "$@" 2>/dev/null) | grep -Eo 'https://[A-Za-z0-9.-]+\.vercel\.app' | head -1
}

aliases() {  # every *.vercel.app address the deployment answers on, as the CLI reports them
  (cd site && $VERCEL inspect "$1" 2>&1) | grep -Eo 'https://[A-Za-z0-9.-]+\.vercel\.app' | sort -u
}

check() {    # $1 deployment address, then the paths to request; also requests every alias
  url=$1; shift; bad=0
  for path in "$@"; do walled "$url$path" || bad=1; done
  for a in $(aliases "$url"); do walled "$a/" || bad=1; done
  return $bad
}

remove() {
  echo "An address answered without the login wall. Removing the deployment $1." >&2
  (cd site && $VERCEL remove "$1" --yes) || echo "could not remove it: remove $1 by hand in the Vercel dashboard NOW" >&2
}

if [ "$MODE" = "--first" ]; then
  tmp=$(mktemp -d)
  mkdir -p "$tmp/.vercel"
  cp site/.vercel/project.json "$tmp/.vercel/project.json"
  printf '<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow, noarchive"><title>Private</title></head><body><p>Private.</p></body></html>\n' > "$tmp/index.html"
  printf 'User-agent: *\nDisallow: /\n' > "$tmp/robots.txt"
  P=$(deploy "$tmp" --prod)
  [ -n "$P" ] || { echo "the placeholder deployment did not return an address; nothing else was uploaded" >&2; exit 1; }
  echo "placeholder (production, one empty page): $P"
  check "$P" / || { remove "$P"; echo "Nothing else was uploaded." >&2; exit 1; }
fi

URL=$(deploy site --environment preview)
[ -n "$URL" ] || { echo "the deployment did not return an address (a first deployment needs: tools/deploy_site.sh --first)" >&2; exit 1; }
echo "deployed (preview): $URL"
check "$URL" / /guide.html /explorer.html /report.html /data/results.json /robots.txt || { remove "$URL"; exit 1; }
echo "All checked addresses ask for a Vercel login. Preview address: $URL"
