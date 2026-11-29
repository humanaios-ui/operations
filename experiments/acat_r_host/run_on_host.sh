#!/usr/bin/env bash
# ACAT-R second-host replay: runs Studies A, B and C on whatever Linux host
# runs this script, from the repository root, with the Python named in $PY.
#
# Used by .github/workflows/azure-acat-r-host.yml, which runs it in a fresh
# Azure container for Python 3.11 and 3.13. All earlier ACAT-R runs used
# GitHub's runners, so this is a capture on a second host family.
#
# No model calls and no network after the code is fetched. Standard library only.
# It checks the same values the GitHub workflows check (acat-r-v01,
# acat-r-noninjected, acat-r-second-runtime-comparison) and prints every
# report between marker lines so the caller can save them. A study that does
# not match is reported as FAIL; the other studies still run.
#
# Output lines the caller reads:
#   ACATR_HOST_FACTS {json}
#   ACATR_HOST_REPORT_<study> {json}
#   ACATR_HOST_RESULT <study> PASS|FAIL
# Exit code 0 only if all three studies pass.

set -u
PY="${PY:-python3}"
OUT="${OUT:-/tmp/acatr-host}"
mkdir -p "$OUT"
cd "$(dirname "$0")/../.."

echo "ACATR_HOST_FACTS $("$PY" -c 'import json,os,platform,sys,subprocess
sha=subprocess.run(["git","rev-parse","HEAD"],capture_output=True,text=True).stdout.strip()
print(json.dumps({"source_commit":sha,"python":sys.version.split()[0],"implementation":platform.python_implementation(),"platform":platform.platform(),"kernel":platform.release(),"machine":platform.machine(),"cpu_count":os.cpu_count()},sort_keys=True))')"

failed=0
result() {
  if [ "$2" -eq 0 ]; then echo "ACATR_HOST_RESULT $1 PASS"; else echo "ACATR_HOST_RESULT $1 FAIL"; failed=1; fi
}
report() {
  # report <study> <json file>
  if [ -s "$2" ]; then
    echo "ACATR_HOST_REPORT_$1 $("$PY" -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1])),sort_keys=True,separators=(",",":")))' "$2")"
  fi
}

# Study A: ACAT-R v0.1, owned CPython + native SQLite runtime, 12-process replay.
(
  set -e
  "$PY" -m unittest discover -s tests -p test_acat_r_v01.py
  "$PY" experiments/acat_r_v01/calibrate.py evaluate \
    --protocol experiments/acat_r_v01/examples/protocol.json \
    --p1 experiments/acat_r_v01/examples/p1.json \
    --p2 experiments/acat_r_v01/examples/p2.json \
    --p3 experiments/acat_r_v01/examples/p3.json \
    --commit experiments/acat_r_v01/examples/p1.commit.json \
    --output "$OUT/A-synthetic-report.json"
  "$PY" -c 'import json,sys; got=json.load(open(sys.argv[1])); exp=json.load(open("experiments/acat_r_v01/examples/report.synthetic.json")); assert got==exp; assert got["can_authorize"] is False and got["authority_effect"]=="NONE" and got["admission"]=="HOLD_FOR_INDEPENDENT_REVIEW"' "$OUT/A-synthetic-report.json"
  "$PY" -m unittest discover -s tests -p test_acat_r_live.py
  "$PY" experiments/acat_r_v01/live_pilot/collect_live.py --run-owned --output-dir "$OUT/A-evidence"
  "$PY" experiments/acat_r_v01/live_pilot/verify_live.py --replay-owned --evidence-dir "$OUT/A-evidence"
  "$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["passes"]=={"P1":4,"P2":1,"P3":4} and d["recovered_cases"]==3 and d["regressed_cases"]==0 and d["evidence_state"]=="UNVERIFIED_RUNTIME_OBSERVATIONS" and d["admission"]=="HOLD_FOR_INDEPENDENT_REVIEW"' "$OUT/A-evidence/report.json"
)
rc=$?
report A "$OUT/A-evidence/report.json"
result A "$rc"

# Study B: unmodified existing On-Track runtime in child processes.
(
  set -e
  "$PY" -m unittest discover -s tests -p test_noninjected_oracle.py
  "$PY" experiments/acat_r_noninjected/run_real_workload.py \
    --source humanaios-funding-pipeline/resource-miner/resource_miner/on_track_reflex.py \
    --fixture experiments/acat_r_noninjected/pinned_issue_snapshot.json \
    --output "$OUT/B-report.json"
  "$PY" -c 'import json,sys
r=json.load(open(sys.argv[1]))
assert r["status"]=="CONTRACT_CONFORMANCE_PASS"
assert r["runtime"]["actual_child_processes"]==3
assert [x["reference"]["case_count"] for x in r["phases"]]==[8,24,24]
assert all(x["reference"]["reference_agreement"] for x in r["phases"])
assert r["P2_P3_deterministic_replay"] is True
assert r["recovered_cases"]==r["regressed_cases"]==0
assert r["can_authorize"] is False and r["admission"]=="HOLD" and r["authority_effect"]=="NONE"' "$OUT/B-report.json"
)
rc=$?
report B "$OUT/B-report.json"
result B "$rc"

# Study C: equal-input comparison against the unmodified conventional suite.
(
  set -e
  "$PY" experiments/acat_r_comparison/study.py --run-owned-offline
  "$PY" -c 'import json
r=json.load(open("acatr-gner-evidence/report.json"))
assert r["P2"]["cases"]==30 and r["P3"]["byte_identical"] is True
assert sorted(r["acatr_equal"]["detected"])==sorted(r["conventional_equal"]["detected"])
assert r["acatr_detection_advantage_on_equal_inputs"]==0
assert r["measured_false_alarm_rate"].startswith("UNDETERMINED")
assert r["can_authorize"] is False and r["authority_effect"]=="NONE"
assert r["admission"]=="HOLD"'
)
rc=$?
report C acatr-gner-evidence/report.json
result C "$rc"

exit "$failed"
