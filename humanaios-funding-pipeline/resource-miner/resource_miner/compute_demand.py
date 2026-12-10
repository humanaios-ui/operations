"""Read-only classification of documented compute provider observations."""

from datetime import datetime, timezone
import re


PROVIDERS = {
    "Salad": ("https://salad.com/download/", "CASH", "CASH_REDEEMABLE_BALANCE"),
    "Golem": (
        "https://docs.golem.network/docs/providers/provider-installation", "TOKEN", "GLM",
    ),
    "Amicable Numbers": (
        "https://sech.me/boinc/Amicable/server_status.php", "VOLUNTEER", "BOINC_CREDIT",
    ),
}


def is_compute_objective(objective):
    return bool(
        re.search(r"\b(?:comput(?:e|ing|ation(?:al)?)|cpu|gpu)\b", objective, re.I)
        and re.search(r"\b(?:tasks?|assignments?|workloads?|demand)\b"
                      r"|\b(?:paid|volunteer)\s+compute\b"
                      r"|\b(?:rent|offer|provide)\b|\bcompute[- ]only\b", objective, re.I)
        and not re.search(r"\b(?:grants?|scholarships?|compute credits?)\b", objective, re.I)
    )


def _timestamp(value):
    if isinstance(value, str):
        try:
            stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if stamp.tzinfo is not None:
                return stamp
        except ValueError:
            pass
    return None


def _salad_fit(device, observation):
    os_name = device.get("os")
    version = device.get("version")
    architecture = device.get("architecture")
    windows_versions = observation.get("windows_versions")
    if os_name and os_name != "windows":
        return "UNSUPPORTED_OS"
    if architecture and architecture != observation.get("architecture"):
        return "UNSUPPORTED_ARCHITECTURE"
    if version is not None and isinstance(windows_versions, list) and version not in windows_versions:
        return "UNSUPPORTED_OS"
    if not (os_name and architecture and version is not None and isinstance(windows_versions, list)):
        return "UNKNOWN"
    # The documented RTX model is a recommendation, not a complete GPU support list.
    gpu, cores, ram = (device.get(key) for key in ("gpu", "cpu_cores", "ram_gb"))
    recommended_cores = observation.get("recommended_cpu_cores")
    recommended_ram = observation.get("recommended_ram_gb")
    if (gpu and gpu == observation.get("recommended_gpu")
            and all(type(n) is int for n in (cores, recommended_cores, recommended_ram))
            and type(ram) in (int, float)
            and cores >= recommended_cores and ram >= recommended_ram):
        return "MEETS_RECOMMENDED_SPECS"
    return "UNKNOWN"


def _golem_fit(device, observation):
    if device.get("architecture") and device["architecture"] != observation.get("architecture"):
        return "UNSUPPORTED_ARCHITECTURE"
    if device.get("environment") == "wsl2" and observation.get("wsl2_supported") is False:
        return "UNSUPPORTED_CONFIGURATION"
    if device.get("os") and device["os"] != observation.get("supported_os"):
        return "UNSUPPORTED_OS"
    if observation.get("requires_kvm") is True and device.get("kvm_accessible") is False:
        return "KVM_ACCESS_REQUIRED"
    if (device.get("os") == "linux" and device.get("architecture") == "x86_64"
            and device.get("kvm_accessible") is True
            and device.get("docker_engine") is True and device.get("compose") is True):
        return "MEETS_HOST_PREREQUISITES"
    return "UNKNOWN"


def classify_provider(row, url, device, now):
    provider = row["source_name"]
    source = PROVIDERS.get(provider)
    observation = row.get("provider_observation")
    if source is None or url != source[0] or not isinstance(observation, dict):
        return None
    _, compensation, mechanism = source
    if provider == "Salad":
        redemptions = observation.get("redemption_options")
        supported_payment = isinstance(redemptions, list) and "PayPal" in redemptions
        hardware_fit = _salad_fit(device, observation)
    elif provider == "Golem":
        supported_payment = observation.get("payment_asset") == "GLM"
        hardware_fit = _golem_fit(device, observation)
    else:
        supported_payment = observation.get("volunteer") is True
        hardware_fit = "UNKNOWN"

    expires = row.get("expires_at")
    expiry = _timestamp(expires)
    stale = expires is not None and (expiry is None or expiry <= now)
    queue = row.get("work_queue_count")
    # A provider documentation page establishes terms, not a current queue.
    availability = "UNKNOWN"
    if not stale and type(queue) is int and queue >= 0:
        availability = "NO_DEMAND_OBSERVED" if queue == 0 else "DEMAND_OBSERVED"
    return {
        "resource_types": ["COMPUTATIONAL_DEMAND"],
        "hardware_fit": hardware_fit,
        "compensation_kind": compensation if supported_payment else "UNKNOWN",
        "payment_mechanism": mechanism if supported_payment else "UNKNOWN",
        "source_verification": "REVERIFICATION_REQUIRED" if stale else "NOT_INDEPENDENTLY_VERIFIED",
        "expires_at": expires if isinstance(expires, str) else None,
        "discovered_at": str(row.get("discovered_at") or "")[:50],
        "work_availability": availability,
        "payout_evidence": "NONE",
    }


def observation_time(value):
    return _timestamp(value) or datetime.now(timezone.utc)
