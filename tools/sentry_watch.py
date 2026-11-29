"""Optional Sentry error reporting for this service (copy of resource_miner/sentry_watch.py; keep the code the same).

Off unless the SENTRY_DSN environment variable is set. The DSN is never in code.
When on, it sends crashes and 500/503 faults only: no request bodies, no local
variables, no user data (send_default_pii=False), no performance tracing.
If sentry-sdk is missing, the service runs exactly as before.
"""
from __future__ import annotations

import os

_on = False


def init(service: str) -> bool:
    """Turn reporting on when SENTRY_DSN is set. Returns True if on."""
    global _on
    dsn = os.environ.get("SENTRY_DSN", "").strip()
    if not dsn:
        return False
    try:
        import sentry_sdk
    except ImportError:
        print("SENTRY_DSN is set but sentry-sdk is not installed; error reporting stays off.")
        return False
    sentry_sdk.init(
        dsn=dsn,
        environment=os.environ.get("SENTRY_ENVIRONMENT")
        or os.environ.get("RAILWAY_ENVIRONMENT_NAME")
        or "production",
        release=os.environ.get("RAILWAY_GIT_COMMIT_SHA") or None,
        server_name=service,
        send_default_pii=False,
        include_local_variables=False,
        max_request_body_size="never",
    )
    sentry_sdk.set_tag("service", service)
    _on = True
    return True


def report(exc: BaseException | None = None) -> None:
    """Send one exception (or the one being handled). Never raises."""
    if not _on:
        return
    try:
        import sentry_sdk

        sentry_sdk.capture_exception(exc)
    except Exception:
        pass
