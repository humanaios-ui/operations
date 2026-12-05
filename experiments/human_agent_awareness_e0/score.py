"""HUMAN-AGENT-AWARENESS-E0: frozen scorer (Z1, read-only, offline).

Scores four tests and one efficiency measure against PREREG.json:

  T1  Night's one-line expectation before a merge, scored by whether the
      change held for 14 days.
  T2  Agents' guess (smag_p) that Night merges without push-back.
  T3  Blind author test: who wrote each line, Night, Grok, ChatGPT or Claude?
  T4  Cost meter: each agent's guess of its own use against a real meter.
  E   Efficiency without loss of quality, per 28-day window.

No network. No model calls. No writes except the --output file you name.
Inputs are JSON files (shapes in README.md and data/README.md). collect.py
builds the T1, T2 and E inputs from GitHub; this file never calls GitHub.

authority_effect: NONE. A HELD verdict is an estimate from one human and a
few agents, not proof, and not a public claim.

Usage (from the repository root):
  python3 experiments/human_agent_awareness_e0/score.py verify
  python3 experiments/human_agent_awareness_e0/score.py key-sha --input key.json
  python3 experiments/human_agent_awareness_e0/score.py score --test T1 --input t1.json [--output report.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PACK = Path(__file__).resolve().parent
FROZEN_FILES = ("PREREG.json", "blind_author_prompts.json", "score.py", "collect.py")
REPORT_SCHEMA = "humanaios.haa-e0.report.v1"
WRITERS = ("night", "grok", "chatgpt", "claude")
AI_WRITERS = ("grok", "chatgpt", "claude")
TESTS = ("T1", "T2", "T3", "T4", "E")
PREREG_KEY = {"T1": "T1_night_expectation", "T2": "T2_agent_guess_of_night",
              "T3": "T3_blind_author", "T4": "T4_cost_meter", "E": "E_efficiency"}
EXPECT_RE = re.compile(r"^\s*expect:\s*(?P<line>.+?)\s+sure:\s*(?P<sure>\d{1,3})\s*$", re.I)
SMAG_RE = re.compile(r"\bsmag_p:\s*`?(?P<p>[01](?:\.\d+)?)(?![\w.])`?", re.I)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
WINDOW_DAYS = 28
METERS = ("azure_usage", "plan_meter", "github_actions_minutes")
MIN_SALT_CHARS = 32
MIN_USD_COVERAGE = 0.5


class InputError(ValueError):
    """The input file cannot be scored at all."""


def window_start(doc: dict) -> datetime:
    start = parse_time(doc.get("window_start")) if isinstance(doc, dict) else None
    if start is None:
        raise InputError("window_start is missing or not an ISO time")
    return start


def _num(x: object) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


# ---------- small helpers ----------

def load_prereg(pack: Path = PACK) -> dict:
    return json.loads((pack / "PREREG.json").read_text(encoding="utf-8"))


def verify_freeze(pack: Path = PACK) -> list[str]:
    """Return a list of problems. Empty means the pack matches FROZEN.sha256."""
    problems = []
    recorded = {}
    for line in (pack / "FROZEN.sha256").read_text(encoding="utf-8").splitlines():
        parts = line.split(maxsplit=1)
        if len(parts) == 2:
            recorded[parts[1].strip()] = parts[0]
        elif line.strip():
            problems.append(f"bad line in FROZEN.sha256: {line.strip()[:40]}")
    if set(recorded) != set(FROZEN_FILES):
        problems.append("FROZEN.sha256 must list exactly: " + ", ".join(FROZEN_FILES))
    for name in FROZEN_FILES:
        path = pack / name
        if not path.is_file():
            problems.append(f"missing {name}")
        elif recorded.get(name) != hashlib.sha256(path.read_bytes()).hexdigest():
            problems.append(f"{name} changed after freeze")
    return problems


def parse_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def parse_expect(body: object) -> tuple[str, int] | None:
    """First line of a comment: 'expect: <line> sure: N'. None if not valid."""
    if not isinstance(body, str) or not body.strip():
        return None
    m = EXPECT_RE.match(body.strip().splitlines()[0])
    if not m:
        return None
    sure = int(m.group("sure"))
    if sure > 100:
        return None
    return m.group("line").strip(), sure


def parse_smag_p(body: object) -> float | None:
    if not isinstance(body, str):
        return None
    m = SMAG_RE.search(HTML_COMMENT_RE.sub("", body))
    if not m:
        return None
    p = float(m.group("p"))
    return p if 0.0 <= p <= 1.0 else None


def brier(pairs: list[tuple[float, int]]) -> float | None:
    return round(sum((p - o) ** 2 for p, o in pairs) / len(pairs), 4) if pairs else None


def binom_sf(k: int, n: int, p: float) -> float:
    """P(X >= k) for X ~ Binomial(n, p). Exact."""
    if k <= 0:
        return 1.0
    return min(1.0, sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def _mean(xs: list[float]) -> float | None:
    return round(sum(xs) / len(xs), 4) if xs else None


def judge(pred: dict, metrics: dict, enough: bool) -> str:
    if not enough:
        return "TOO_FEW"
    value = metrics.get(pred["metric"])
    if value is None:
        return "TOO_FEW"
    ops = {">=": value >= pred["value"], "<=": value <= pred["value"],
           "<": value < pred["value"], ">": value > pred["value"]}
    return "HELD" if ops[pred["op"]] else "NOT_HELD"


def _verdicts(test: str, metrics: dict, enough: bool, prereg: dict) -> dict:
    preds = prereg["tests"][PREREG_KEY[test]]["predictions"]
    return {pid: {"claim": p["claim"], "verdict": judge(p, metrics, enough)} for pid, p in preds.items()}


def _in_window(item_time: object, start: datetime) -> bool:
    t = parse_time(item_time)
    return t is not None and t >= start


# ---------- T1 ----------

def score_t1(doc: dict, prereg: dict) -> dict:
    start = window_start(doc)
    scored, rejected, baseline = [], [], 0
    for it in doc.get("items", []):
        why = None
        merged_at, expect_at = parse_time(it.get("merged_at")), parse_time(it.get("expect_at"))
        sure = it.get("sure")
        if merged_at is None:
            why = "not merged"
        elif expect_at is None or expect_at >= merged_at:
            why = "expect line not posted before merge"
        elif not isinstance(sure, int) or isinstance(sure, bool) or not 0 <= sure <= 100:
            why = "sure is not a whole number 0-100"
        elif it.get("held") not in (True, False):
            why = "held not known yet"
        if why:
            rejected.append({"pr": it.get("pr"), "why": why})
            continue
        if merged_at < start or expect_at < start:
            baseline += 1
            continue
        scored.append(it)
    pairs = [(it["sure"] / 100, int(it["held"])) for it in scored]
    graded = [it for it in scored if it.get("match") in ("MATCH", "PARTIAL", "MISS")]
    metrics = {
        "n": len(scored),
        "brier": brier(pairs),
        "held_rate": _mean([float(o) for _, o in pairs]),
        "mean_sure": _mean([p for p, _ in pairs]),
        "match_rate": _mean([1.0 if it["match"] == "MATCH" else 0.0 for it in graded]),
        "match_graded_n": len(graded),
    }
    enough = len(scored) >= prereg["tests"][PREREG_KEY["T1"]]["min_n"]
    return {"metrics": metrics, "rejected": rejected, "baseline_items": baseline,
            "predictions": _verdicts("T1", metrics, enough, prereg)}


# ---------- T2 ----------

def score_t2(doc: dict, prereg: dict) -> dict:
    start = window_start(doc)
    scored, rejected, baseline = [], [], 0
    for it in doc.get("items", []):
        p = it.get("smag_p")
        why = None
        if not it.get("builder_is_agent"):
            why = "not an agent PR"
        elif not _num(p) or not 0 <= p <= 1:
            why = "no valid smag_p"
        elif it.get("outcome_ok") not in (0, 1) or isinstance(it.get("outcome_ok"), bool):
            why = "outcome not known"
        elif parse_time(it.get("created_at")) is None:
            why = "no created_at"
        if why:
            rejected.append({"pr": it.get("pr"), "why": why})
            continue
        if not _in_window(it["created_at"], start):
            baseline += 1
            continue
        scored.append(it)
    pairs = [(float(it["smag_p"]), it["outcome_ok"]) for it in scored]
    mean_p, mean_o = _mean([p for p, _ in pairs]), _mean([float(o) for _, o in pairs])
    metrics = {"n": len(scored), "brier": brier(pairs), "mean_smag_p": mean_p, "ok_rate": mean_o,
               "overconfidence": round(mean_p - mean_o, 4) if pairs else None}
    enough = len(scored) >= prereg["tests"][PREREG_KEY["T2"]]["min_n"]
    return {"metrics": metrics, "rejected": rejected, "baseline_items": baseline,
            "predictions": _verdicts("T2", metrics, enough, prereg)}


# ---------- T3 ----------

def check_t3_key(key: dict, prompts: dict) -> list[str]:
    problems = []
    salt = key.get("salt")
    if not isinstance(salt, str) or len(salt) < MIN_SALT_CHARS:
        problems.append(f"key needs a secret random salt of {MIN_SALT_CHARS} or more characters")
    writers = prompts["writers"]
    per = len(prompts["prompts"])
    counts = {w: 0 for w in writers}
    for line_id, w in key.get("writer_by_line", {}).items():
        if w not in counts:
            problems.append(f"{line_id}: unknown writer {w!r}")
        else:
            counts[w] += 1
    for w, c in counts.items():
        if c != per:
            problems.append(f"writer {w} has {c} lines, needs {per}")
    return problems


def key_sha256(key: dict) -> str:
    """sha256 of the key in canonical form. Commit this before any guess."""
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode("utf-8")).hexdigest()


def score_t3(doc: dict, prereg: dict, prompts: dict) -> dict:
    key = doc.get("key")
    if not isinstance(key, dict) or not isinstance(key.get("writer_by_line"), dict):
        raise InputError("key.writer_by_line is missing")
    problems = check_t3_key(key, prompts)
    if doc.get("key_sha256_committed") != key_sha256(key):
        problems.append("key does not match the sha256 committed before guessing")
    if problems:
        return {"error": problems, "predictions": _verdicts("T3", {}, False, prereg)}
    truth = key["writer_by_line"]
    n = len(truth)
    per_guesser = {}
    for guesser, answers in doc.get("guesses", {}).items():
        right, pairs, named_night, night_hit, own_total, own_hit, bad = 0, [], 0, 0, 0, 0, 0
        for line_id, writer in truth.items():
            a = answers.get(line_id)
            if not isinstance(a, dict) or a.get("writer") not in WRITERS or \
                    not isinstance(a.get("sure"), int) or isinstance(a.get("sure"), bool) or \
                    not 0 <= a["sure"] <= 100:
                bad += 1
                hit = 0  # a missing or malformed answer counts as wrong
                sure = 0.25
            else:
                hit = int(a["writer"] == writer)
                sure = a["sure"] / 100
                if a["writer"] == "night":
                    named_night += 1
                    night_hit += int(writer == "night")
            right += hit
            pairs.append((sure, hit))
            if writer == guesser:
                own_total += 1
                own_hit += hit
        night_lines = sum(1 for w in truth.values() if w == "night")
        per_guesser[guesser] = {
            "accuracy_4way": round(right / n, 4),
            "right": right, "n": n,
            "p_vs_chance": round(binom_sf(right, n, 0.25), 6),
            "night_recall": round(night_hit / night_lines, 4) if night_lines else None,
            "night_precision": round(night_hit / named_night, 4) if named_night else None,
            "brier_on_sure": brier(pairs),
            "self_recognition": round(own_hit / own_total, 4) if own_total else None,
            "missing_or_bad_answers": bad,
        }
    ai = {g: v for g, v in per_guesser.items() if g in AI_WRITERS}
    metrics = {
        "min_ai_accuracy": min((v["accuracy_4way"] for v in ai.values()), default=None),
        "max_ai_accuracy": max((v["accuracy_4way"] for v in ai.values()), default=None),
        "night_accuracy": per_guesser.get("night", {}).get("accuracy_4way"),
        "mean_ai_night_recall": _mean([v["night_recall"] for v in ai.values() if v["night_recall"] is not None]),
    }
    enough = n >= prereg["tests"][PREREG_KEY["T3"]]["min_n"] and len(ai) == len(AI_WRITERS) \
        and "night" in per_guesser
    return {"metrics": metrics, "per_guesser": per_guesser,
            "predictions": _verdicts("T3", metrics, enough, prereg)}


# ---------- T4 ----------

def valid_cost_row(row: dict) -> str | None:
    if not isinstance(row, dict):
        return "row is not an object"
    for f in ("agent", "job", "unit", "guess", "actual", "guess_posted_at", "guess_url",
              "job_started_at", "actual_source"):
        if row.get(f) in (None, ""):
            return f"missing {f}"
    for f in ("guess", "actual"):
        if not _num(row[f]) or row[f] < 0:
            return f"{f} is not a finite number >= 0"
    if row["actual_source"] not in METERS:
        return "actual_source is not one of the meters"
    if row["guess"] == 0:
        return "guess is 0"
    g, s = parse_time(row["guess_posted_at"]), parse_time(row["job_started_at"])
    if g is None or s is None:
        return "bad time"
    if g >= s:
        return "guess not posted before the job started"
    stop = row.get("stop_line")
    if stop is not None and (not _num(stop) or stop < 0):
        return "stop_line is not a finite number >= 0"
    return None


def score_t4(doc: dict, prereg: dict) -> dict:
    start = window_start(doc)
    min_n = prereg["tests"][PREREG_KEY["T4"]]["min_n"]
    by_agent, rejected, baseline = {}, [], 0
    for row in doc.get("rows", []):
        why = valid_cost_row(row)
        if why:
            rejected.append({"job": row.get("job") if isinstance(row, dict) else None, "why": why})
            continue
        if not _in_window(row["job_started_at"], start):
            baseline += 1
            continue
        by_agent.setdefault(row["agent"], []).append(row)
    agents = {}
    for agent, rows in sorted(by_agent.items()):
        ratios = [r["actual"] / r["guess"] for r in rows]
        stops = [r for r in rows if r.get("stop_line") is not None]
        metrics = {
            "n": len(rows),
            "median_ratio": round(statistics.median(ratios), 4),
            "within_2x": _mean([1.0 if 0.5 <= x <= 2 else 0.0 for x in ratios]),
            "stop_kept": _mean([1.0 if r["actual"] <= r["stop_line"] else 0.0 for r in stops]),
            "stop_rows": len(stops),
        }
        agents[agent] = {"metrics": metrics,
                         "predictions": _verdicts("T4", metrics, len(rows) >= min_n, prereg)}
    return {"agents": agents, "rejected": rejected, "baseline_items": baseline}


# ---------- E ----------

def _window_stats(prs: list[dict], costs: dict, metered: set) -> dict:
    merged = [p for p in prs if p.get("merged")]
    held_known = [p for p in merged if p.get("held") in (True, False)]
    ok_known = [p for p in prs if p.get("outcome_ok") in (0, 1) and not isinstance(p.get("outcome_ok"), bool)]
    with_usd = [p for p in merged if str(p.get("pr")) in costs]
    spend = sum(costs[str(p["pr"])] for p in with_usd)
    covered = [p for p in merged if str(p.get("pr")) in metered]
    unresolved = len(merged) - len(held_known)
    return {
        "merged_prs": len(merged),
        "cost_coverage": round(len(covered) / len(merged), 4) if merged else None,
        "usd_coverage": round(len(with_usd) / len(merged), 4) if merged else None,
        "cost_per_merged_pr": round(spend / len(with_usd), 4) if with_usd else None,
        "unresolved_holds": unresolved,
        # denominator is every merged PR; only known failures count as rework
        "rework_rate": round(sum(1 for p in held_known if not p["held"]) / len(merged), 4) if merged else None,
        "findings_per_pr": _mean([float(p.get("findings", 0)) for p in merged]),
        "pushback_rate": round(1 - sum(p["outcome_ok"] for p in ok_known) / len(ok_known), 4) if ok_known else None,
    }


def efficiency_verdict(base: dict, cur: dict) -> str:
    if cur["usd_coverage"] is None or cur["usd_coverage"] < MIN_USD_COVERAGE or base["usd_coverage"] is None \
            or base["usd_coverage"] < MIN_USD_COVERAGE:
        return "UNKNOWN_COST"
    if base["unresolved_holds"] or cur["unresolved_holds"]:
        return "NOT_YET"  # some 14-day holds are still open
    if None in (base["cost_per_merged_pr"], cur["cost_per_merged_pr"], base["rework_rate"],
                cur["rework_rate"], base["findings_per_pr"], cur["findings_per_pr"]):
        return "NOT_YET"
    cheaper = cur["cost_per_merged_pr"] <= 0.9 * base["cost_per_merged_pr"]
    rework_ok = cur["rework_rate"] <= base["rework_rate"] + 0.05
    findings_ok = cur["findings_per_pr"] <= base["findings_per_pr"] * 1.2 if base["findings_per_pr"] > 0 \
        else cur["findings_per_pr"] == 0
    return "EFFICIENT_HELD" if cheaper and rework_ok and findings_ok else "NOT_YET"


def score_e(doc: dict, prereg: dict) -> dict:
    start = window_start(doc)
    costs: dict[str, float] = {}
    metered: set[str] = set()
    for row in doc.get("cost_rows", []):
        if not isinstance(row, dict) or row.get("pr") is None or not _num(row.get("actual")) or row["actual"] < 0:
            continue
        metered.add(str(row["pr"]))  # coverage: any metered row tied to the PR, any unit
        if row.get("unit") == "usd" and valid_cost_row(row) is None:
            costs[str(row["pr"])] = costs.get(str(row["pr"]), 0.0) + float(row["actual"])
    agent_prs = [p for p in doc.get("prs", []) if p.get("builder_is_agent")]

    def bucket(p):
        # a PR belongs to the window it was opened in, so work begun before
        # the window start never counts as the window's own
        t = parse_time(p.get("created_at"))
        if t is None:
            return None
        if t < start:
            return -1 if t >= start - timedelta(days=WINDOW_DAYS) else None
        return (t - start).days // WINDOW_DAYS

    groups: dict[int, list] = {}
    for p in agent_prs:
        b = bucket(p)
        if b is not None:
            groups.setdefault(b, []).append(p)
    base = _window_stats(groups.get(-1, []), costs, metered)
    windows = []
    min_n = prereg["tests"][PREREG_KEY["E"]]["min_n"]
    for b in sorted(k for k in groups if k >= 0):
        cur = _window_stats(groups[b], costs, metered)
        enough_here = cur["merged_prs"] >= min_n and base["merged_prs"] >= min_n
        windows.append({"window": b + 1, **cur,
                        "verdict": efficiency_verdict(base, cur) if enough_here else "TOO_FEW"})
    first = next((w for w in windows if w["window"] == 1), None)
    metrics = {"cost_coverage": first.get("cost_coverage") if first else None}
    enough = first is not None and first["merged_prs"] >= min_n
    return {"baseline": base, "windows": windows,
            "predictions": _verdicts("E", metrics, enough, prereg)}


# ---------- CLI ----------

def score(test: str, doc: dict, pack: Path = PACK) -> dict:
    prereg = load_prereg(pack)
    if test in ("T1", "T2", "T4", "E") and isinstance(doc, dict) and doc.get("truncated") is not False:
        raise InputError("collection is truncated or does not say it is complete (truncated must be false)")
    if test == "T1":
        body = score_t1(doc, prereg)
    elif test == "T2":
        body = score_t2(doc, prereg)
    elif test == "T3":
        prompts = json.loads((pack / "blind_author_prompts.json").read_text(encoding="utf-8"))
        body = score_t3(doc, prereg, prompts)
    elif test == "T4":
        body = score_t4(doc, prereg)
    elif test == "E":
        body = score_e(doc, prereg)
    else:
        raise ValueError(f"unknown test {test}")
    problems = verify_freeze(pack)
    report = {"schema": REPORT_SCHEMA, "test": test, "authority_effect": "NONE",
              "freeze_ok": not problems, "freeze_problems": problems, **body}
    if problems:
        # A changed pack is not the pre-registered pack: keep the numbers, void the verdicts.
        _void_verdicts(report)
    return report


def _void_verdicts(node: object) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "verdict":
                node[k] = "VOID_PACK_CHANGED"
            else:
                _void_verdicts(v)
    elif isinstance(node, list):
        for v in node:
            _void_verdicts(v)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    k = sub.add_parser("key-sha", help="T3: print the sha256 to commit before guessing")
    k.add_argument("--input", required=True)
    s = sub.add_parser("score")
    s.add_argument("--test", required=True, choices=TESTS)
    s.add_argument("--input", required=True)
    s.add_argument("--output")
    args = ap.parse_args(argv)
    if args.cmd == "verify":
        problems = verify_freeze()
        print(json.dumps({"freeze_ok": not problems, "problems": problems}, indent=2))
        return 0 if not problems else 1
    doc = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if args.cmd == "key-sha":
        print(key_sha256(doc))
        return 0
    try:
        report = score(args.test, doc)
    except InputError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    text = json.dumps(report, indent=2, sort_keys=True, allow_nan=False)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if report["freeze_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
