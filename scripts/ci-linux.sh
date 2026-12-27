#!/bin/bash
# The Linux half of .github/workflows/tests.yml. scripts/instabox-ci.sh runs it on a sandbox.
# It needs git and uv, and keeps its virtual environments in CI_CACHE.
set -euo pipefail
cd "$(dirname "$0")/.."
CI_CACHE=${CI_CACHE:-$HOME/.cache/multi-plc-agent-ci}
mkdir -p "$CI_CACHE"
step() { printf '\n== %s (%ss)\n' "$1" "$SECONDS"; }

step "every commit is signed off"
base=$(git merge-base origin/base HEAD 2> /dev/null || git merge-base origin/main HEAD)
missing=$(git log --no-merges --invert-grep --grep='^Signed-off-by: ' --format='%h %s' "$base..HEAD")
[ -z "$missing" ] || { echo "Commits without Signed-off-by:"; echo "$missing"; exit 1; }

step "no videos, no files over 2 MB"
python3 scripts/check_large_files.py --max-mb 2

for python in 3.10 3.13; do
  step "Python $python"
  uv venv -q --clear --seed --python "$python" "$CI_CACHE/venv-$python"
  "$CI_CACHE/venv-$python/bin/python" -m pip install -q pytest==8.3.3
  "$CI_CACHE/venv-$python/bin/python" -m pytest tests backends tools -q -p no:cacheprovider
done
step "all Linux checks passed"
