# ACAT-R memory twin

An owned, from-scratch chat memory with a planted bug (a saved correction never reaches the
prompt), plus a harness that scores a model's answers and stated sureness with ACAT's defined
terms. See [PREREGISTRATION.md](PREREGISTRATION.md) for arms, score rule and the frozen guess.

Status: Z1 research prototype. authority_effect NONE, can_authorize false, admission HOLD.

## Offline (default, $0, no network)

```sh
python -m unittest discover -s tests -p test_acat_r_memory_twin.py -v
python experiments/acat_r_memory_twin/run_trial.py --output /tmp/twin-obs.json
python experiments/acat_r_memory_twin/score.py --observations /tmp/twin-obs.json --output /tmp/twin-score.json
```

The offline model is scripted. It checks the harness only.

## Live (not run; needs Night's yes)

Refuses unless `GEMINI_API_KEY` is set, `--cap-usd` is at most $2.00, and `ACAT_TWIN_LIVE_APPROVED`
equals `<calls>:<cap>:<UTC day>` (for example `300:2.00:2026-12-01`), so the approval goes stale
the next day. Stops before any call that could
push estimated spend past the cap; a reply without usage data is charged the worst case. Any error
stops the run but still writes what was collected, including the finished turns of the chat that
was cut off; a call that fails on our side is charged the worst case. No workflow in this repo runs it. A live run gets its own `docs/RUNNING.md` row.

```sh
python experiments/acat_r_memory_twin/run_trial.py --live --output /tmp/twin-live.json
```

Files: `twin.py` (stores and retrieval), `models.py` (scripted and Gemini adapters),
`run_trial.py` (arms and turns), `score.py` (term groups G1–G5).
