# REVERSE-PLAN-E0 — read-only INTENT-OS planning candidate

Operator requested reverse goal planning and approved development and testing.
Authority effect NONE. Graph remains PROPOSED. No admission, dispatch, deployment,
merge, new queue, or change to allocator policy.

Precedence: INTENT_GRAPH.yaml, tools/intent_graph_v1_0.py, PRIORITY_QUEUE.md,
priority_queue_engine.py, existing canonical cockpit and its page generator,
#1143 and #1549. Baseline commit 3e241a31a2505947330c149a5eb15937cc527479.

## Reproduce from a clean candidate checkout

Existing graph validator requires PyYAML; Node.js supports ES modules.

    node experiments/intent_os_reverse_plan_e0/test-planner.mjs
    python3 -B experiments/intent_os_reverse_plan_e0/snapshot.py | node experiments/intent_os_reverse_plan_e0/cli.mjs V-HAIOS
    python3 -B experiments/intent_os_reverse_plan_e0/snapshot.py | node experiments/intent_os_reverse_plan_e0/cli.mjs O-QUEUE --html

The snapshot bridge uses the existing strict loader and validator. It refuses
a dirty checkout or validator errors and reports warnings. The CLI emits JSON
or an escaped HTML section to stdout. It does not write output files. The
snapshot is a local observation, not an authenticated receipt or transaction;
the clean-check and recheck do not prove immunity to concurrent change.
Use a dedicated isolated checkout for verification. Arbitrary caller-provided
snapshots are not trusted provenance.

The planner walks incoming realizes edges for goal scope, then grounds,
measures, enforces and constrains for associated controls, with visited sets.
It exposes open conflicts touching that scope, even when the other endpoint
is outside it. These are semantic relations, not a task dependency graph.
Existing node status and sources are preserved. A LIVE measurement instrument
does not prove an outcome. Unmapped work and missing receipts stay UNKNOWN.
The graph has no authenticated goal-to-queue mapping; do not fabricate one.
The planner can display caller-reported, revision-matched allocator observations
as unverified; even a READY report never grants readiness here. The local CLI
does not accept these observations. The existing allocator alone determines
execution readiness. No readiness score is calculated, and output order is
lexical, not a work priority.

The HTML section is a specimen for the existing cockpit, not a new work
surface or generated board page. Canonical board wiring, verified allocator
receipt intake and browser acceptance are deliberately not claimed. Integrate
through the existing cockpit and page generator after exact-head review;
do not patch generated pages or expand worker routes. Private human goals not
mapped to a graph node return UNKNOWN; do not create public personal records.

## Evidence and limits

22/22 synthetic assertions executed successfully in the isolated JavaScript
evaluator when authoring planner.mjs and test-planner.mjs. Not a native Node
run or independent verification. Snapshot adapter and CLI are not yet run
against a clean native checkout. No live allocator calls, provider calls,
human-time measurement, or benefit established. Falsifier: loss of an open
conflict, unsupported evidence/readiness, changed inputs, or any authority
or task-state change. Candidate requires native replay, canonical graph
validation, independent review and cockpit acceptance before integration.
