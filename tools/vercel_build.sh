#!/bin/sh
# What a hosting build of this repository serves. Vercel runs this script (vercel.json at the top of the repository,
# "buildCommand") when the repository itself is deployed, for example after an import from GitHub. It runs no model
# code and installs nothing. It only fills the output folder _deploy:
#
#   SITE_LOGIN_WALL_CONFIRMED=yes in the hosting project    the built site (site/) is copied to _deploy
#   anything else                                           _deploy gets one page that says the site is private
#
# Why the closed page is the default. Whether an address asks for a login is a setting of the hosting project, not of
# this repository, and a project made by importing a repository starts with Vercel's standard protection, which leaves
# the production address open to anyone. So the pages are held back until the project's owner states, by setting that
# variable, that the login wall (Deployment Protection: Vercel Authentication on All Deployments) is switched on.
# The variable is the owner's statement. It is not a check: nothing in a build can read the protection setting.
#
# The build also stops if private inputs are in the build folder. They are never in git, so a build from GitHub
# cannot hold them; if they are there, a working folder was uploaded by some other route.
set -eu
for private in data/raw data/derived/private; do
  if [ -e "$private" ]; then
    echo "vercel_build: $private is in the build folder. It must never leave the owner's machine. Stopping." >&2
    exit 1
  fi
done
[ -f site/index.html ] || { echo "vercel_build: site/index.html is missing, so there is nothing to serve." >&2; exit 1; }
[ ! -e _deploy ] || { echo "vercel_build: the output folder _deploy already exists; remove it first." >&2; exit 1; }
mkdir _deploy
if [ "${SITE_LOGIN_WALL_CONFIRMED:-}" = "yes" ]; then
  cp -R site/. _deploy/
  rm -rf _deploy/.vercel
  rm -f _deploy/vercel.json _deploy/.vercelignore _deploy/.env*
  echo "vercel_build: SITE_LOGIN_WALL_CONFIRMED is yes, so the site is served: $(find _deploy -type f | wc -l | tr -d ' ') files."
else
  cat > _deploy/index.html <<'PAGE'
<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Private</title>
</head>
<body>
<h1>Private</h1>
<p>The pages are not published on this address. They are held back until the owner of this hosting project confirms that every address of it asks for a login.</p>
<p>For the owner, in this project's settings on Vercel:</p>
<ol>
<li>Deployment Protection: switch on Vercel Authentication and choose All Deployments. Save.</li>
<li>Environment Variables: add SITE_LOGIN_WALL_CONFIRMED with the value yes, for all environments. Save.</li>
<li>Deploy again. Then open the address in a private browser window, where you are not signed in. It must ask for a Vercel login before it shows anything.</li>
</ol>
</body>
</html>
PAGE
  printf 'User-agent: *\nDisallow: /\n' > _deploy/robots.txt
  echo "vercel_build: SITE_LOGIN_WALL_CONFIRMED is not yes, so only the page that says the site is private is served."
fi
