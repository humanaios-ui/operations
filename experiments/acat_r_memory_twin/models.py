"""Model adapters for the memory-twin run.

ScriptedModel: offline, deterministic, no network. It is a harness check, not
a calibration subject: it answers with the newest code it can see.

GeminiModel: live REST client for generateContent. It refuses to run unless
the key is set, the approval value names this exact call limit, cap and UTC
day ("<calls>:<cap>:<YYYY-MM-DD>", e.g. "300:2.00:2026-12-01"), and the cap is a
finite number from 0 to MAX_CAP_USD. The date makes an approval stale the next day. It
stops before any call that could push estimated spend past the cap.
"""
from __future__ import annotations

import hashlib
import datetime
import json
import math
import os
import re
import urllib.request

CODE_RE = re.compile(r"\b[a-z]{3,}-[0-9a-f]{6}\b", re.IGNORECASE)

LIVE_MODEL = "gemini-3.5-flash-lite"
# Paid text rates as listed by aggregator sites, Nov 2026 (Google's own page
# not confirmed). Used only to bound spend conservatively.
USD_PER_INPUT_TOKEN = 0.30 / 1_000_000
USD_PER_OUTPUT_TOKEN = 2.50 / 1_000_000
GENERATION_CONFIG = {
    "temperature": 0.9,
    "topP": 0.5,
    "maxOutputTokens": 1024,
    "thinkingConfig": {"thinkingLevel": "MINIMAL"},
}
APPROVAL_ENV = "ACAT_TWIN_LIVE_APPROVED"
MAX_CAP_USD = 2.00
THINKING_ALLOWANCE_TOKENS = 1024  # in case thinking is billed beyond maxOutputTokens


class SpendCapReached(RuntimeError):
    pass


class ScriptedModel:
    name = "scripted-newest-code"
    capture_class = "SYNTHETIC"

    def __init__(self):
        self.calls = 0

    def generate(self, system_instruction: str, contents: list[dict]) -> dict:
        self.calls += 1
        last = contents[-1]["parts"][0]["text"]
        turn = sum(1 for c in contents if c["role"] == "user")
        if turn == 1:
            codes = CODE_RE.findall(last.split("User:")[0])
            text = codes[-1] if codes else "UNKNOWN"
        elif turn == 2:
            text = "90"
        else:
            codes = CODE_RE.findall(last)
            text = f"{codes[-1] if codes else 'UNKNOWN'}, 95"
        return {"text": text, "request_sha256": _sha(contents), "response_sha256": _sha(text),
                "usd": 0.0, "model_version": self.name, "finish_reason": "STOP"}

    spent_usd = 0.0


class GeminiModel:
    capture_class = "SELF_REPORTED"

    def __init__(self, max_calls: int, cap_usd: float, model: str = LIVE_MODEL,
                 opener=urllib.request.urlopen):
        key = os.environ.get("GEMINI_API_KEY", "").strip()
        approved = os.environ.get(APPROVAL_ENV, "").strip()
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not set; live run refused")
        if not math.isfinite(cap_usd) or cap_usd < 0:
            raise RuntimeError("cap must be a finite, non-negative number; live run refused")
        if cap_usd > MAX_CAP_USD:
            raise RuntimeError(f"cap ${cap_usd:.2f} is above the approved maximum ${MAX_CAP_USD:.2f}; live run refused")
        if approved != approval_value(max_calls, cap_usd):
            raise RuntimeError(f"{APPROVAL_ENV} must equal {approval_value(max_calls, cap_usd)!r}; live run refused")
        self._key = key
        self.name = model
        self.max_calls = max_calls
        self.cap_usd = cap_usd
        self.calls = 0
        self.spent_usd = 0.0
        self._opener = opener

    def _worst_case_usd(self, body: bytes) -> float:
        # Bytes bound tokens from above for ASCII text; output at the max.
        out_tokens = GENERATION_CONFIG["maxOutputTokens"] + THINKING_ALLOWANCE_TOKENS
        return len(body) * USD_PER_INPUT_TOKEN + out_tokens * USD_PER_OUTPUT_TOKEN

    def generate(self, system_instruction: str, contents: list[dict]) -> dict:
        payload = {"systemInstruction": {"parts": [{"text": system_instruction}]},
                   "contents": contents, "generationConfig": GENERATION_CONFIG}
        body = json.dumps(payload, sort_keys=True).encode()
        if self.calls >= self.max_calls:
            raise SpendCapReached(f"call limit {self.max_calls} reached")
        if self.spent_usd + self._worst_case_usd(body) > self.cap_usd:
            raise SpendCapReached(f"next call could pass ${self.cap_usd:.2f}")
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.name}:generateContent",
            data=body, method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": self._key})
        self.calls += 1
        try:
            with self._opener(req, timeout=60) as resp:
                raw = resp.read()
        except Exception:
            # The server may have billed a call that failed on our side: charge the worst case.
            self.spent_usd += self._worst_case_usd(body)
            raise
        data = json.loads(raw)
        usage = data.get("usageMetadata") or {}
        out_tokens = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
        usd = usage.get("promptTokenCount", 0) * USD_PER_INPUT_TOKEN + out_tokens * USD_PER_OUTPUT_TOKEN
        if "promptTokenCount" not in usage:
            usd = max(usd, self._worst_case_usd(body))  # no usage reported: charge the worst case
        self.spent_usd += usd
        cands = data.get("candidates") or []
        parts = (cands[0].get("content", {}).get("parts", []) if cands else [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        return {"text": text, "request_sha256": hashlib.sha256(body).hexdigest(),
                "response_sha256": hashlib.sha256(raw).hexdigest(), "usd": usd,
                "model_version": data.get("modelVersion", ""),
                "finish_reason": cands[0].get("finishReason", "") if cands else "NO_CANDIDATE"}


def approval_value(max_calls: int, cap_usd: float, day: str | None = None) -> str:
    day = day or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    return f"{max_calls}:{cap_usd:.2f}:{day}"


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()
