#!/bin/sh
# Redeploy site/ as a PREVIEW deployment of the existing private Vercel project "ilha-andosol-model".
# Never a production deployment, never a custom domain. The deployment is checked without cookies afterwards: if any
# page answers without the login wall it is removed again and the script fails.
#
#   .venv/bin/python run_all.py site      # rebuild site/ first (run_all.py without arguments does this too)
#   tools/deploy_site.sh
#
# site/ must already be linked to the project (site/.vercel/project.json; see README, "Private site").
set -eu
cd "$(dirname "$0")/.."
PROJECT="ilha-andosol-model"
VERCEL="${VERCEL_BIN:-npx --yes vercel}"

[ -f site/index.html ] || { echo "site/ is not built: run .venv/bin/python run_all.py site" >&2; exit 1; }
[ -f site/.vercel/project.json ] || { echo "site/ is not linked to the Vercel project $PROJECT (see README, Private site)" >&2; exit 1; }
grep -q "\"projectName\"[[:space:]]*:[[:space:]]*\"$PROJECT\"" site/.vercel/project.json || {
  echo "site/.vercel/project.json does not name the project $PROJECT; refusing to deploy" >&2; exit 1; }

# the folder must pass the non-disclosure scan and the site checks before anything leaves this machine
.venv/bin/python -m pytest -q tests/test_nda.py tests/test_site.py

URL=$(cd site && $VERCEL deploy --yes --target=preview 2>/dev/null | tail -1)
case "$URL" in https://*) ;; *) echo "deployment did not return a URL: $URL" >&2; exit 1 ;; esac
echo "deployed: $URL"

fail=0
for path in / /guide.html /explorer.html /data/results.json; do
  code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 30 "$URL$path")
  echo "  without login  $path  ->  HTTP $code"
  case "$code" in 401|403|302|307) ;; *) fail=1 ;; esac
done
if [ "$fail" -ne 0 ]; then
  echo "A page answered without the login wall. Removing the deployment." >&2
  (cd site && $VERCEL remove "$URL" --yes) || echo "could not remove it: remove $URL by hand in the Vercel dashboard" >&2
  exit 1
fi
echo "All checked paths ask for a login. Preview URL: $URL"
