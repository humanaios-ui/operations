# ACAT-MUTATION-E0 run 2026-11-29 — findings

Found by the fixing agent F while writing tests. Written into this file by the runner R, because F's file tool refused report files. Not fixed in this run (README step 4).

## 1. Evidence-link scope check can be escaped with `..` (low severity, real)

`exposure()` (`agent_coordination/acat_loop.py`, lines 86–88) checks evidence links against a pattern whose last part `[A-Za-z0-9_./#-]{1,200}` allows `.` and `/`. So
`https://github.com/humanaios-ui/operations/blob/../../../other-org/other-repo` is accepted. A browser resolves it to `https://github.com/other-org/other-repo`, outside the operations repo, which the error text says must be refused.

- R checked: the pattern accepts that string (`re.fullmatch` → True).
- Impact is limited: refs are stored as `*_unverified` and the summary marks them `AWAITING_INDEPENDENT_REF_VERIFICATION`.
- Possible fix: refuse `/..` and `./` path segments, or parse the URL and compare the normalised path. Needs its own PR and Night's ratify.
- No test added for it in this run: the unmutated tool would fail such a test, and the run requires the fixed tests to pass on the unmutated tool.

## 2. Note, not a bug

`thread()` passes `item.get("body") or ""` to `parse()`. A body that is truthy but not a string would raise `AttributeError`. GitHub's API returns a string or null, so this does not happen in practice.

## 3. From R's survivor review (test gap, not a code bug)

No test, old or new, checks that `read_history` refuses **P1 and P2 by the same account when only two records exist** (H mutants `cmp_boundary#9`, `int_plus_one#11` survive both arms). That is the tool's core independence rule. Worth one added test in a follow-up PR.
