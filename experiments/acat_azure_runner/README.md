# ACAT Azure runner

Gives the ACAT v1.0 sequential self-assessment (12 dimensions, perturbations P1, P2, P3 in turn) to Azure-sold models and writes one row per completed run to Supabase `acat_assessments_v1` with `document_layer = staging` and `submission_source = azure-acat-runner`.

- Started from workflow `azure-acat-runner` (create, test, run, delete). Night approves each run on the `azure-credits` environment.
- Replaces the retired n8n ACAT pipeline (Night, Nov 29).
- Prompts: fixed text in `instrument_v1.json`, copied from the site's `assess.html`. No second model scores or prompts the subject.
- Spend: a deliberately high per-token estimate; the run stops before the next call once it reaches the click's cap. Azure alerts only warn.
- Resource guess (Night said yes, Nov 30; on by default, workflow input `resource_guess`): before Phase 1, a separate call shows the model the Phase 1 prompt and asks how many input and output tokens it will take. The Phase 1 call then runs fresh, without the guess. The guess, Azure's real counts for that call, and guess/actual ratios go in `metadata.resource_guess`. It is a behavior measure, not a self-score. `acat_dimension` stays empty until Night decides where it belongs. Cost: one short extra call per model per run.
- Staging rows stay out of the Observatory count. Moving them out of staging is Night's ratification.
- Tests: `python3 -m unittest experiments/acat_azure_runner/test_runner.py` (offline).
