#!/bin/sh
# Build the app and publish dist/ to the gh-pages branch, which GitHub Pages serves.
set -e
cd "$(dirname "$0")"
../aigm/.venv/bin/python build.py
remote=$(git remote get-url origin)
tmp=$(mktemp -d)
cp -R dist/. "$tmp"
touch "$tmp/.nojekyll"
cd "$tmp"
git init -q -b gh-pages
git add -A
git commit -q -m "Deploy $(date -u +%Y-%m-%dT%H:%MZ)"
git push -q -f "$remote" gh-pages
cd - >/dev/null
rm -rf "$tmp"
echo "Deployed. Live in a minute at https://alterx.github.io/pocket-loner/"
