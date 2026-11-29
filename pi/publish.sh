#!/bin/bash
# Collect Pi-hole stats and push the sanitized stats.json to GitHub Pages.
# Runs from poojith8's crontab every 10 minutes. No sudo. Uses a repo-scoped deploy key.
set -euo pipefail
export PATH=/usr/local/bin:/usr/bin:/bin
DIR="$HOME/pihole-dashboard"; REPO="$DIR/repo"
exec 9>"$DIR/.lock"; flock -n 9 || exit 0
cd "$REPO"
git fetch -q origin main
git reset -q --hard origin/main
python3 "$DIR/collect.py" "$REPO/stats.json"
git add stats.json
git diff --cached --quiet && exit 0
# Keep history small: fold consecutive stats updates into one commit.
if [ "$(git log -1 --format=%s)" = "Update Pi-hole stats" ]; then
  git commit -q --amend -m "Update Pi-hole stats" --date=now
else
  git commit -q -m "Update Pi-hole stats"
fi
git push -q --force-with-lease origin HEAD:main
echo "$(date '+%F %T') pushed"
