#!/usr/bin/env bash
# Refresh the data, rebuild the page and publish it:   ./update.sh
#
# The page is only committed and pushed when the download and every check
# succeed. If anything fails, the script stops and the published page stays as
# it was.
set -euo pipefail
cd "$(dirname "$0")"

has_remote=false
if git rev-parse --abbrev-ref --symbolic-full-name '@{u}' >/dev/null 2>&1; then
  has_remote=true
  git pull --ff-only --quiet          # pick up the weekly automatic update first
fi

uv run --frozen python -m eredivisie.build --refresh

git add docs
if git diff --cached --quiet; then
  echo "Nothing changed: the published page is already up to date."
else
  git commit --quiet -m "Data update $(date +%F)"
  echo "Committed the new page."
fi

if $has_remote; then
  git push --quiet
  echo "Published. GitHub Pages shows the new version within a minute or two."
else
  echo "No GitHub remote configured yet, so nothing was pushed."
fi
