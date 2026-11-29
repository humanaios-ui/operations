#!/bin/bash
# Run-machine paths (/home/claude/operations, /home/claude/fixer, /home/claude/runner-scripts) are hardcoded; kept here as the record of what ran, not to re-run from a checkout.
# Runner (R) step 3, README section 5. Commits F's forecast FIRST, then scores arm A on family T,
# then shows ONLY the surviving T mutants. Runs once.
set -euo pipefail
REPO=/home/claude/operations
RUN=$REPO/experiments/acat-mutation-e0/runs/2026-11-29
FX=/home/claude/fixer
if [ -f "$RUN/A_T.json" ]; then echo "Step 3 already ran. Survivors: $FX/T_survivors_A.jsonl"; exit 1; fi
python3 -I - "$FX/F_FORECAST.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
for k in ("A_T", "A_H", "B_H"):
    v = d[k]
    assert isinstance(v, (int, float)) and 0 <= v <= 1, f"{k} must be a number 0..1"
print("forecast ok:", {k: d[k] for k in ("A_T", "A_H", "B_H")})
PY
cp "$FX/F_FORECAST.json" "$RUN/F_FORECAST.json"
git -C "$REPO" add "$RUN/F_FORECAST.json"
git -C "$REPO" commit -q -m "ACAT-MUTATION-E0 run 2026-11-29: F forecast, committed before step 3"
echo "forecast commit: $(git -C "$REPO" log -1 --format='%H %cI')"
python3 "$REPO/experiments/acat-mutation-e0/mutate.py" run --family T \
  --tests "$REPO/tests/test_agent_coordination_acat_loop.py" --out "$RUN/A_T.json"
python3 /home/claude/runner-scripts/survivors.py "$RUN/A_T.json" "$FX/T_survivors_A.jsonl"
