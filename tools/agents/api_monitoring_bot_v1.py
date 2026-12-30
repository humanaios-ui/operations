#!/usr/bin/env python3
"""API monitoring E0: explicit offline checks and opt-in live probes.
Builder v1.7 compliant · monitoring_tool
HumanAIOS

No provider is queried in the default mode. Live probes require --live,
and recording requires a separate --record flag. A configured client,
mock heartbeat or absent secret is classified as unverified.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOL_NAME = "api_monitoring_bot_v1"
TOOL_VERSION = "1.0.0"
TOOL_CATEGORY = "monitoring_tool"

try:
    import requests
except ImportError:
    requests = None


def probe_metaculus():
    if requests is None:
        return {"status": "UNKNOWN", "reason": "requests dependency missing"}
    token = os.getenv("METACULUS_TOKEN")
    if not token:
        return {"status": "UNKNOWN", "reason": "token not configured"}
    try:
        response = requests.get(
            "https://www.metaculus.com/api/v0/",
            headers={"Authorization": f"Token {token}"},
            timeout=5,
        )
        return {"status": "PASS" if response.status_code == 200 else "FAIL",
                "reason": f"HTTP {response.status_code}"}
    except requests.RequestException as exc:
        return {"status": "FAIL", "reason": type(exc).__name__}


def probe_supabase():
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
    if not url or not key:
        return {"status": "UNKNOWN", "reason": "credentials not configured"}
    try:
        from supabase import create_client
        data = create_client(url, key).table("pipeline_health").select("integration_name").limit(1).execute()
        return {"status": "PASS", "reason": "pipeline_health read completed"}
    except Exception as exc:
        return {"status": "FAIL", "reason": type(exc).__name__}


def collect(live=False):
    if not live:
        return {name: {"status": "NOT_RUN", "reason": "offline default; --live required"}
                for name in ("metaculus", "supabase", "railway", "anthropic")}
    return {
        "metaculus": probe_metaculus(),
        "supabase": probe_supabase(),
        "railway": {"status": "UNKNOWN", "reason": "no independently verified health endpoint"},
        "anthropic": {"status": "NOT_RUN", "reason": "no live Anthropic probe implemented or authorized"},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-all", action="store_true", help="compatibility alias; offline by default")
    parser.add_argument("--smoke-test", action="store_true", help="offline structural probe")
    parser.add_argument("--live", action="store_true", help="explicitly query Metaculus and Supabase")
    parser.add_argument("--record", action="store_true", help="write observed live results to Supabase; requires --live")
    parser.add_argument("--out", help="optional JSON evidence path")
    args = parser.parse_args(argv)
    if args.record and not args.live:
        parser.error("--record requires --live")
    if args.smoke_test and (args.live or args.record):
        parser.error("--smoke-test is offline only")
    results = collect(live=args.live and not args.smoke_test)
    packet = {"schema": "humanaios.api-monitor.e0", "authority_effect": "NONE",
              "mode": "LIVE_OPT_IN" if args.live else "OFFLINE",
              "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "checks": results}
    payload = json.dumps(packet, indent=2, sort_keys=True)
    print(payload)
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    if args.record:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from _shared.supabase_client import write_to_pipeline_health
        failures = []
        for name, observation in results.items():
            if observation["status"] not in ("PASS", "FAIL"):
                continue
            ok = write_to_pipeline_health(
                status="ok" if observation["status"] == "PASS" else "error",
                integration_name=name, note=observation["reason"])
            if not ok:
                failures.append(name)
        if failures:
            print("Evidence recording failed for: " + ", ".join(failures), file=sys.stderr)
            return 2
    if any(item["status"] == "FAIL" for item in results.values()):
        return 1
    if args.live and any(item["status"] != "PASS" for item in results.values()):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
