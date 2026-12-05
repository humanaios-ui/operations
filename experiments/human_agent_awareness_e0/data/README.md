# Data for HUMAN-AGENT-AWARENESS-E0

Empty on purpose. Nothing is collected until the pack merges and Night says yes to each part.

## `cost_rows.jsonl` (T4 and E), one JSON object per line

The T4 input file is `{"window_start": "<merge time>", "truncated": false, "rows": [<rows>]}`. `truncated` must be `false`, which says every row for the window is in; otherwise the scorer refuses the file.

| Field | Meaning |
|---|---|
| `agent` | who did the job: `claude`, `grok`, `chatgpt`, `gpt-pr-agent`, `azure-acat-runner:<model>`, or a visiting agent's name |
| `job` | short name of the job, such as `review PR 1500` |
| `pr` | the PR the job served, or `null` |
| `unit` | `usd`, `tokens`, `pct_weekly_cap` or `actions_minutes`. E's cost per PR uses `usd` rows only; its coverage counts a row in any unit. |
| `guess` | the agent's guess of its use, before the job (a number above 0) |
| `stop_line` | where the agent said it would stop, in the same unit, or `null` |
| `guess_posted_at` | when the guess was posted (ISO time). Must be before `job_started_at`. |
| `guess_url` | where the guess was posted: a PR or issue comment, a commit, or the runner's metadata. Required. |
| `job_started_at` | when the job started |
| `actual` | the real use, from the meter |
| `actual_source` | exactly one of `azure_usage`, `plan_meter`, `github_actions_minutes`; any other value is rejected |
| `actual_read_at` | when the meter was read |

The guess and the meter reading come from different places. An agent never fills `actual` from its own count.

Azure ACAT runner guesses (`metadata.resource_guess`, PR #1469) do not count in T4 yet. The runner records the guess and Azure's count, but not when the guess was made or when the job started, so the scorer cannot check the order. They count only once a runner row can fill every required field above (including `guess_url` and both times) and a new version of this pack states how the runner's separate input and output token counts map to `guess` and `actual`.

## T3 files (after Night says yes to the blind author test)

- `t3/lines.json`: `{"L01": "line text", ...}`, 48 lines, no writer.
- `t3/KEY_SHA256`: the output of `score.py key-sha --input key.json`, committed before any guess.
- `t3/guesses/<guesser>.json`: `{"L01": {"writer": "grok", "sure": 60}, ...}` for guesser `night`, `grok`, `chatgpt` or `claude`.
- `t3/key.json`: `{"salt": "<secrets.token_hex(32)>", "seed": N, "writer_by_line": {"L01": "night", ...}}`, committed only after every guess file. The salt keeps anyone from finding the key by trying seeds against the hash.

The scorer takes one file: `{"key": <key.json>, "key_sha256_committed": "<KEY_SHA256>", "guesses": {"night": {...}, ...}}`.
