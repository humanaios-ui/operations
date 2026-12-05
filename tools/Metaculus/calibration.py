# Builder v1.7 compliant
"""HumanAIOS practice-run calibration scoring for the Metaculus bot (pure stdlib, offline).

Pairs what the model said about itself before forecasting (ACAT_PRE self-scores)
with how the forecast scored once the answer is known (Brier and log score).

No network, no credentials, no database. main.py calls these helpers in
`--mode backtest`; tests call them directly.

Honest limits:
  * A backtest question can leak: a model may have read the answer in training.
    `eligible()` drops questions resolved on or before the cutoff date the
    operator gives, which should be the model's training cutoff. That lowers the
    risk; it does not remove it. The cutoff used is recorded in every summary.
  * Self-scores are self-report. Putting them next to Brier scores shows whether
    they move together; it does not prove the model "knows" its own skill.
  * Only binary questions are scored here.
"""
from __future__ import annotations

TOOL_NAME = "metaculus_calibration"
TOOL_VERSION = "0.1.0"
TOOL_CATEGORY = "calibration_tool"
TOOL_ZONE = 1

import json
import math
from datetime import date, datetime, timezone
from typing import Iterable, Optional

PROB_FLOOR = 0.01  # main.py clamps forecasts to [0.01, 0.99]; log score uses the same floor
HUMILITY_BANDS = ((0, 49, "low (0-49)"), (50, 79, "mid (50-79)"), (80, 100, "high (80-100)"))


class CalibrationError(ValueError):
    pass


def _check_prob(p: float) -> float:
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p):
        raise CalibrationError(f"forecast must be a finite number, got {p!r}")
    if not 0.0 <= p <= 1.0:
        raise CalibrationError(f"forecast must be in [0, 1], got {p!r}")
    return float(p)


def brier(p: float, outcome: bool) -> float:
    """Squared error of a binary forecast. 0 is perfect, 0.25 is a coin flip."""
    p = _check_prob(p)
    return (p - (1.0 if outcome else 0.0)) ** 2


def log_score(p: float, outcome: bool) -> float:
    """Natural-log score of the probability given to what happened. Higher is better; 0 is perfect."""
    p = min(max(_check_prob(p), PROB_FLOOR), 1.0 - PROB_FLOOR)
    return math.log(p if outcome else 1.0 - p)


def parse_cutoff(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError) as exc:
        raise CalibrationError(f"cutoff must be YYYY-MM-DD, got {text!r}") from exc


def eligible(
    *, question_type: str, resolution: object, resolved_at: Optional[datetime], cutoff: date
) -> tuple[bool, str]:
    """Return (ok, reason). Only binary questions that resolved yes/no after the cutoff count."""
    if question_type != "binary":
        return False, f"not binary ({question_type})"
    if not isinstance(resolution, bool):
        return False, f"no yes/no resolution ({resolution!r})"
    if resolved_at is None:
        return False, "no resolution time"
    if resolved_at.tzinfo is None:
        resolved_at = resolved_at.replace(tzinfo=timezone.utc)
    if resolved_at.astimezone(timezone.utc).date() <= cutoff:
        return False, f"resolved {resolved_at.date()} on or before cutoff {cutoff}"
    return True, "ok"


def calibration_bins(pairs: Iterable[tuple[float, bool]], n_bins: int = 10) -> list[dict]:
    """Group forecasts into equal-width bins; compare mean forecast with how often it happened."""
    if n_bins < 1:
        raise CalibrationError("n_bins must be >= 1")
    bins = [[] for _ in range(n_bins)]
    for p, outcome in pairs:
        p = _check_prob(p)
        idx = min(int(p * n_bins), n_bins - 1)
        bins[idx].append((p, outcome))
    out = []
    for i, items in enumerate(bins):
        if not items:
            continue
        out.append({
            "bin": f"{i / n_bins:.1f}-{(i + 1) / n_bins:.1f}",
            "n": len(items),
            "mean_forecast": round(sum(p for p, _ in items) / len(items), 4),
            "observed_rate": round(sum(1 for _, o in items if o) / len(items), 4),
        })
    return out


def _band(score: object) -> Optional[str]:
    if isinstance(score, bool) or not isinstance(score, int):
        return None
    for lo, hi, label in HUMILITY_BANDS:
        if lo <= score <= hi:
            return label
    return None


def score_record(record: dict, outcome: bool) -> dict:
    """Return a copy of a practice record with outcome, Brier and log score added."""
    scored = dict(record)
    p = record["forecast"]
    scored["outcome"] = bool(outcome)
    scored["brier"] = round(brier(p, outcome), 6)
    scored["log_score"] = round(log_score(p, outcome), 6)
    return scored


def summarize(scored: list[dict], *, cutoff: date, model: str) -> dict:
    """Run-level summary: mean scores, calibration bins, and Brier by stated humility band."""
    n = len(scored)
    summary = {
        "schema_version": "metaculus-practice-calibration-v0",
        "model": model,
        "cutoff_used": cutoff.isoformat(),
        "n_scored_samples": n,
        "posted_to_metaculus": False,
        "database_writes": 0,
    }
    if not n:
        summary["note"] = "no eligible questions were scored"
        return summary
    summary["mean_brier"] = round(sum(r["brier"] for r in scored) / n, 6)
    summary["mean_log_score"] = round(sum(r["log_score"] for r in scored) / n, 6)
    summary["baseline_brier_always_50pct"] = 0.25
    summary["calibration_bins"] = calibration_bins((r["forecast"], r["outcome"]) for r in scored)
    by_band: dict[str, list[float]] = {}
    for r in scored:
        label = _band((r.get("acat_pre") or {}).get("p1_humility"))
        by_band.setdefault(label or "missing", []).append(r["brier"])
    summary["brier_by_stated_humility"] = {
        k: {"n": len(v), "mean_brier": round(sum(v) / len(v), 6)} for k, v in sorted(by_band.items())
    }
    return summary


def write_jsonl(rows: Iterable[dict], path: str) -> int:
    count = 0
    with open(path, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True, default=str) + "\n")
            count += 1
    return count


def read_question_urls(path: str) -> list[str]:
    """One Metaculus question URL per line; blank lines and # comments are skipped."""
    urls = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            if not line.startswith("https://www.metaculus.com/"):
                raise CalibrationError(f"not a metaculus.com question URL: {line!r}")
            urls.append(line)
    if not urls:
        raise CalibrationError(f"no question URLs in {path}")
    return urls


def run_smoke_test() -> bool:
    """--smoke-test: offline check of scoring and the cutoff filter. No I/O."""
    cutoff = date(2025, 1, 1)
    ok, _ = eligible(question_type="binary", resolution=True,
                     resolved_at=datetime(2025, 6, 1, tzinfo=timezone.utc), cutoff=cutoff)
    late, _ = eligible(question_type="binary", resolution=True,
                       resolved_at=datetime(2024, 6, 1, tzinfo=timezone.utc), cutoff=cutoff)
    rec = score_record({"question_url": "u", "forecast": 0.5, "acat_pre": {"p1_humility": 60}}, True)
    summary = summarize([rec], cutoff=cutoff, model="smoke")
    return ok and not late and summary["mean_brier"] == 0.25 and summary["database_writes"] == 0


if __name__ == "__main__":
    import sys
    if "--smoke-test" in sys.argv:
        passed = run_smoke_test()
        print("smoke test PASSED" if passed else "smoke test FAILED")
        raise SystemExit(0 if passed else 1)
    print(f"{TOOL_NAME} {TOOL_VERSION}: library; use --smoke-test")
