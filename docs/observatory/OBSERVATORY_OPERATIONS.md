# Observatory — update mechanism, reproduction and authorization

**State:** Z1 DRAFT FOR HUMAN REVIEW. **Authority effect:** NONE. Visualization is not authority; nothing here is enabled, merged, deployed or published.

## Determination: existing resources suffice
Reused: GitHub Actions events and exact-head check runs, the `on-track-reflex-observe.yml` concurrency pattern, the provenance style of `tools/system_graph_render_v1_0.py`, `tools/render_workflow_inventory.py`. No Truth Maintenance or Signal Router component exists in the repo (proposed integration only). Full deterministic regeneration takes ~3 ms; selective reuse showed no measurable saving, so no cache, database, event bus or monitor was built.

## Event pipeline (`tools/observatory_dashboard_v1_0.py run`)
1. Identify changed source (event classification; malformed payload → HOLD).
2. Determine affected claims and dependencies.
3. Per claim: RECOMPUTE / VALIDATED REUSE / HOLD.
4. Validate (schema, ladder, SVG safety, secret-like tokens).
5. Regenerate SVG, report, manifest.
6. Publish only the public-safe whitelist; restricted keys are dropped and counted.

Guards: idempotency key (source SHA + input hash); content-hash no-op excluding generation time; own-output paths and bot actor ignored; workflow concurrency group with cancel-in-progress; CI claim valid only when check-run `head_sha` equals the observed SHA, otherwise STALE/UNKNOWN. On failure the last valid snapshot is left byte-identical and `tools/observatory_status_v1_0.py` (independent of the generator) writes `observatory-status.json` and `.svg` showing last valid SHA/time and failure class.

## Reproduce
```
python3 tools/observatory_dashboard_v1_0.py collect --out build/obs   # read-only gh calls
python3 tools/observatory_dashboard_v1_0.py run --help                # build / run --publish
python3 tools/observatory_status_v1_0.py --help
python3 -m unittest tools.tests.test_observatory_dashboard            # PyYAML needed for workflow tests
```
Run `collect` before committing so the observed SHA is the base commit; the manifest binds to that SHA, never to the output commit. Stable image path: `docs/observatory/operations-observatory.svg`.

## Human authorization steps (NOT performed)
1. Review `.github/workflows/observatory-update.yml` and merge.
2. Set repo variable `OBSERVATORY_ENABLED=true` (unset = every job skipped; dry-run artifact only).
3. Schedule: uncomment `schedule:` (marked REQUIRES EXPLICIT AUTHORIZATION) and add a `docs/RUNNING.md` entry.
4. Publication: separate reviewed change adding a write-permission job, or a human PR from the artifact. No auto-publish exists.

## Proposed README snippet (README untouched; public/private boundary review needed first)
```
![Operations Observatory snapshot](docs/observatory/operations-observatory.svg)
```

## Limitations
Review-thread scan partial (first 100 of 131 open PRs); GitHub has no thread-level trigger (covered by review events and the disabled schedule); small text on phones — use the Markdown report; PNG not committed (no repo PNG tooling; Chrome render used for verification only); SCVC timer state UNKNOWN; human usefulness UNKNOWN.
