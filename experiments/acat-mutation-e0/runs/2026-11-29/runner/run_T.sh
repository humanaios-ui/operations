#!/bin/bash
# Run-machine paths (/home/claude/operations, /home/claude/fixer, /home/claude/runner-scripts) are hardcoded; kept here as the record of what ran, not to re-run from a checkout.
# Fixer may run this as often as it likes: scores a test file on family T only, prints T survivors.
set -euo pipefail
REPO=/home/claude/operations
TESTS=$(realpath "$1")
OUT=$(mktemp -d)/T_try.json
python3 "$REPO/experiments/acat-mutation-e0/mutate.py" check --tests "$TESTS" --times 1 > "$OUT.check" || { cat "$OUT.check"; echo "unmutated check FAILED or file refused"; exit 1; }
python3 "$REPO/experiments/acat-mutation-e0/mutate.py" run --family T --tests "$TESTS" --out "$OUT"
python3 /home/claude/runner-scripts/survivors.py "$OUT" "$OUT.survivors"
