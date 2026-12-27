#!/bin/bash
# Run the Linux checks of one commit on your instabox sandbox, from this computer.
#   scripts/instabox-ci.sh [commit]            default: HEAD
#   scripts/instabox-ci.sh --report [commit]   also set the "instabox" status on GitHub (push the commit first)
# INSTABOX_BOX names the sandbox; without it, your only sandbox is used.
# The sandbox runs scripts/ci-linux.sh from that commit, so test only commits you trust.
set -euo pipefail
cd "$(dirname "$0")/.."
report=
if [ "${1:-}" = --report ]; then report=1; shift; fi
sha=$(git rev-parse --verify "${1:-HEAD}^{commit}")
name=$(basename "$(git remote get-url origin)" .git)
box=${INSTABOX_BOX:-$(instabox ls --json | python3 -c '
import json, sys
boxes = [b["name"] for b in json.load(sys.stdin)]
print(boxes[0] if len(boxes) == 1 else "")')}
[ -n "$box" ] || { echo "Set INSTABOX_BOX to the sandbox to use." >&2; exit 2; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
exec 9> "${XDG_RUNTIME_DIR:-/tmp}/instabox-ci-$name.lock"
flock 9
dir=/data/home/ci-$name # its own folder; nothing else on the sandbox is touched
instabox exec "$box" -- "mkdir -p $dir && git init -q --bare $dir/repo.git"
instabox ssh-config "$box" > "$tmp/ssh"
export GIT_SSH_COMMAND="ssh -F $tmp/ssh"
git push -q --force "instabox-$box:$dir/repo.git" "$sha:refs/heads/ci" "refs/remotes/origin/main:refs/heads/base"

echo "instabox $box: $name ${sha:0:10}"
code=0
ssh -F "$tmp/ssh" -o ServerAliveInterval=30 "instabox-$box" "set -e
  cd $dir
  rm -rf work && git clone -q -b ci repo.git work && cd work && git checkout -q --detach $sha
  CI_CACHE=$dir/cache bash scripts/ci-linux.sh" || code=$?
# 255 means the connection failed, not a test.
[ "$code" != 255 ] || { echo "Lost the connection to $box; no result." >&2; exit 2; }
if [ -n "$report" ]; then
  state=success text="Linux checks passed"
  [ "$code" = 0 ] || { state=failure text="Linux checks failed"; }
  gh api "repos/{owner}/{repo}/statuses/$sha" -f state=$state -f context=instabox -f description="$text" > /dev/null
  echo "GitHub status instabox: $state"
fi
exit "$code"
