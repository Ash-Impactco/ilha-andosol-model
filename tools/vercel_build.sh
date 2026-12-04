#!/bin/sh
# What a hosting build of this repository serves. Vercel runs this script (vercel.json at the top of the repository,
# "buildCommand") when the repository itself is deployed: after an import from GitHub, and at every push to a
# connected hosting project. It runs no model code and installs nothing. It copies the built site (site/) into the
# output folder _deploy, without the hosting files that sit in site/ for deployments of that folder alone.
#
# From DECISIONS D26 to D29 this script was a gate: it served one page saying that the site was private unless the
# hosting project's owner had confirmed a login wall with an environment variable. The owner then decided that the
# hosted site is open to anyone, as the repository already was (D28). The gate and the variable are gone; whether an
# address asks for a login is again only a setting of the hosting project.
#
# The build still stops if private inputs are in the build folder. They are never in git, so a build from GitHub
# cannot hold them; if they are there, a working folder was uploaded by some other route.
set -eu
for private in data/raw data/derived/private; do
  if [ -e "$private" ]; then
    echo "vercel_build: $private is in the build folder. It must never leave the owner's machine. Stopping." >&2
    exit 1
  fi
done
[ -f site/index.html ] || { echo "vercel_build: site/index.html is missing, so there is nothing to serve." >&2; exit 1; }
if [ -e _deploy ]; then
  # A hosting build starts from a fresh checkout, so an output folder that is already there can only be a leftover
  # restored from the build cache: it is replaced. Anywhere else this script does not touch a folder it did not make.
  [ "${VERCEL:-}" = "1" ] || { echo "vercel_build: the output folder _deploy already exists; remove it first." >&2; exit 1; }
  rm -rf _deploy
fi
mkdir _deploy
cp -R site/. _deploy/
rm -rf _deploy/.vercel
rm -f _deploy/vercel.json _deploy/.vercelignore _deploy/.env*
echo "vercel_build: the site is served: $(find _deploy -type f | wc -l | tr -d ' ') files."
