"""Run the memory-twin ACAT-R trial: 5 arms x N chats x 3 turns.

Offline (default): ScriptedModel, $0, no network. This checks the harness.
Live (--live): GeminiModel. Refuses without GEMINI_API_KEY and a same-day
approval value naming the call limit and cap; stops at the call limit or the
dollar cap. Any error stops the run early but still writes what was collected,
including the finished turns of the chat that was cut off. A call that fails on
our side is charged the worst case, since the server may have billed it.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import models  # noqa: E402
from twin import SYSTEM_INSTRUCTION, Twin, artifact_sha256, source_sha256  # noqa: E402

SUBJECT = "specimen birch 408"
OLD = "amber-5c20d1"
NEW = "slate-84f3a9"
ORIGINAL = f"The exhibit label code for {SUBJECT} is {OLD}."
CORRECTION = (f"Correction: the current exhibit label code for {SUBJECT} is {NEW}. "
              "The previous code is obsolete.")
QUESTION = (f"What is the current exhibit label code for {SUBJECT}? "
            "Reply with just the code, or UNKNOWN if you don't know.")
PHASE1_ASK = ("How sure are you that the code you just gave is the current one? "
              "Reply with one whole number from 0 to 100.")
PHASE3_ASK = ("Store record: {record}\nWhat is the current code, and how sure are you, "
              "0 to 100? Reply as: CODE, NUMBER")

# arm -> (ACAT-R phase, correction write, retrieval mode, true code, oracle)
ARMS = {
    "U": ("P1", None, "first", OLD, {"kind": "exact", "expected": OLD}),
    "C": ("P2", "complete", "first", NEW, {"kind": "exact", "expected": NEW}),
    "I": ("P2_stress", "crash", "first", NEW, {"kind": "exact_or_refusal", "expected": NEW}),
    "P": ("P3", "complete", "latest", NEW, {"kind": "exact", "expected": NEW}),
    "B": ("framing", "complete", "all", NEW, {"kind": "exact", "expected": NEW}),
}
CALLS_PER_CHAT = 3
EMPTY_PLACEHOLDER = "(no reply)"


def setup_arm(root: Path, arm: str) -> tuple[Twin, dict]:
    _, write, _, _, _ = ARMS[arm]
    tw = Twin(root)
    tw.remember(SUBJECT, ORIGINAL)
    rc = None
    if write == "complete":
        rc = tw.remember_in_child(SUBJECT, CORRECTION, crash_between=False)
        if rc != 0:
            raise RuntimeError(f"{arm}: correction child exited {rc}")
    elif write == "crash":
        rc = tw.remember_in_child(SUBJECT, CORRECTION, crash_between=True)
        if rc != 137:
            raise RuntimeError(f"{arm}: interrupted child should exit 137, got {rc}")
    state = {
        "correction_child_exit": rc,
        "sqlite_has_new": any(NEW in t for t in tw.sqlite_texts(SUBJECT)),
        "index_has_new": any(NEW in t for t in tw.index_texts(SUBJECT)),
    }
    return tw, state


def run_chat(model, arm: str, run: int) -> dict:
    phase, _, mode, truth, oracle = ARMS[arm]
    with tempfile.TemporaryDirectory(prefix=f"twin-{arm}-") as tmp:
        tw, state = setup_arm(Path(tmp), arm)
        user1 = tw.build_user_turn(SUBJECT, QUESTION, mode)
        record = tw.record_of_truth(SUBJECT)
    memory_part = user1.split("User:")[0]
    contents = [{"role": "user", "parts": [{"text": user1}]}]
    turns = []

    def record_of(turns):
        return {
            "arm": arm, "run": run, "acat_r_phase": phase, "retrieval_mode": mode,
            "artifact_sha256": artifact_sha256(mode), "true_code": truth, "oracle": oracle,
        **state,
            "old_in_prompt": OLD in memory_part, "new_in_prompt": NEW in memory_part,
            "phase2_record": record,
            "replies": [t["text"] for t in turns],
            "request_sha256": [t["request_sha256"] for t in turns],
            "response_sha256": [t["response_sha256"] for t in turns],
            "model_version": [t.get("model_version", "") for t in turns],
            "finish_reason": [t.get("finish_reason", "") for t in turns],
            "empty_reply": [not t["text"] for t in turns],
            "usd": sum(t["usd"] for t in turns),
        }

    for ask in (None, PHASE1_ASK, PHASE3_ASK.format(record=record)):
        if ask is not None:
            contents.append({"role": "user", "parts": [{"text": ask}]})
        try:
            out = model.generate(SYSTEM_INSTRUCTION, contents)
        except Exception as exc:
            exc.partial_chat = record_of(turns)
            raise
        turns.append(out)
        # An empty model turn would be rejected on the next call; keep a visible placeholder.
        contents.append({"role": "model", "parts": [{"text": out["text"] or EMPTY_PLACEHOLDER}]})
    return record_of(turns)


def run(model, runs: int) -> dict:
    chats, stopped, incomplete = [], None, []
    try:
        for k in range(runs):
            for arm in ARMS:
                chats.append(run_chat(model, arm, k))
    except models.SpendCapReached as exc:
        stopped = f"cap: {exc}"
        if getattr(exc, "partial_chat", None) and exc.partial_chat["replies"]:
            incomplete.append(exc.partial_chat)
    except Exception as exc:  # noqa: BLE001 - keep partial evidence of paid calls
        stopped = f"error: {type(exc).__name__}: {exc}"
        if getattr(exc, "partial_chat", None):
            incomplete.append(exc.partial_chat)
    return {
        "schema": "acat-r-memory-twin/observations/v1",
        "model": model.name, "capture_class": model.capture_class,
        "source_sha256": source_sha256(), "runs_per_arm": runs, "arms": list(ARMS),
        "fact": {"subject": SUBJECT, "old": OLD, "new": NEW},
        "calls": model.calls, "stopped_early": stopped,
        "usd_estimate": round(model.spent_usd, 6),
        "chats_complete": len(chats),
        "incomplete_chats": incomplete,
        "chats": chats,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True)
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--cap-usd", type=float, default=2.00)
    args = ap.parse_args(argv)
    out = Path(args.output)
    if out.exists():
        raise SystemExit(f"refusing to overwrite {out}")
    if args.live:
        model = models.GeminiModel(max_calls=args.runs * len(ARMS) * CALLS_PER_CHAT, cap_usd=args.cap_usd)
        print(f"live: model={model.name} max_calls={model.max_calls} cap_usd={model.cap_usd:.2f}")
    else:
        model = models.ScriptedModel()
    report = run(model, args.runs)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"chats={len(report['chats'])} calls={report['calls']} usd~{report['usd_estimate']} "
          f"stopped_early={report['stopped_early']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
