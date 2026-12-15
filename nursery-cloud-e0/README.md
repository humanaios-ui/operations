# Nursery Cloud E0

A single Railway observer accepts signed status from the MacBook Air and Pro and checks for missing receipts every 30 seconds. Each Mac has a six-minute window. The observer records the deadline, the time it detected the missing receipt, and the time fresh evidence resumed. A missing receipt describes what the cloud received. Sleep, connectivity loss, and a stopped sender can produce the same observation.

## Runtime

Deploy this directory as one Railway replica. Mount a persistent volume at `/data` and set `NURSERY_DB_PATH=/data/observer.sqlite3`. E0 uses SQLite on that volume for receipt and gap evidence. E1 can use the existing HumanAIOS Supabase project for durable tasks. The observer makes no changes to Supabase jobs, Coordinator admissions, or execution authority.

| Variable | Value |
| --- | --- |
| `NURSERY_AUDIENCE` | A stable name for this monitor. Use a different name for a test deployment |
| `NURSERY_DEVICE_KEYS` | JSON mapping the two device IDs to distinct raw Ed25519 public keys encoded as lowercase hex |
| `NURSERY_INGEST_TOKEN` | Random secret for sending signed status |
| `NURSERY_STATUS_TOKEN` | Separate random secret for reading status |
| `NURSERY_DB_PATH` | Path to SQLite on the volume |

The Railway health endpoint is `GET /healthz`. An authenticated `GET /v1/status` returns per-device state and the latest 100 gap events for the existing Attention Router to consume. The bearer-protected `POST /v1/receipts` accepts only an envelope signed by a pinned device key. The observer stores digests, times and signatures. The local evidence file stays on the Mac.

## Planned inactivity

Use `node mac_status.cjs plan START_EPOCH END_EPOCH` from the installed sender directory. The observer accepts a signed window of at most 24 hours when it has a fresh status for that device and the window begins before its next receipt deadline. During the window the device shows `PLANNED_INACTIVITY`. After the window it shows `AWAITING_RESUMPTION` until a fresh status arrives or the six-minute grace period passes. Windows cannot relabel an existing gap. The other Mac keeps its own deadline.

## Connect the Mac receipts

Invoke `send_receipt.py` from the existing local completion hook after it has written a receipt. Pass the completion time from that receipt and its exact evidence file. Provide the ingestion token through the local secret environment and pass the local Ed25519 PEM signing key path. The cloud receives the corresponding public key. The observer accepts only fresh status and treats a repeat of the same evidence as a duplicate.

The packaged `mac_status.cjs` also supports an independent one-minute LaunchAgent. It signs a fresh observation of the local Nursery health endpoint and hashes the retained handoff state locally. The live cloud status reports local health separately from the timing of the signed feed. This lets observation continue even after a bounded local assignment expires.

```sh
python send_receipt.py --url "$NURSERY_OBSERVER_URL" \
  --audience "$NURSERY_AUDIENCE" --device "$NURSERY_DEVICE_ID" \
  --observed-at "$COMPLETION_EPOCH" --evidence "$COMPLETION_RECEIPT_PATH" \
  --key "$NURSERY_SIGNING_KEY_PATH"
```

## E0 acceptance

Run `python -m unittest -v` from this directory. For live acceptance, verify a signed receipt from each Mac, let their feeds go quiet for six minutes, and read both recorded gaps from the cloud. Restart the observer during the trial to verify the deadlines survive. Resume a Mac feed and verify that its recovery appears once. Treat a failed health check as observer unavailability. The live trial depends on verified Railway cost capacity and the two Mac sender bindings.
