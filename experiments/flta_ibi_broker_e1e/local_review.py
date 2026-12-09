"""One fixed, synthetic broker review using a cached, network-isolated Ollama image."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

from comparison import CASES, replay


def packet():
    _, fixture, resource, _ = next(row for row in CASES if row[0] == "restricted_resource")
    chain, = replay(fixture, resource)["chains"]
    auth = chain["authorization"]
    if auth["authority_effect"] != "NONE" or chain["outcome"]["execution_claimed"]:
        raise ValueError("broker boundary changed")
    return {"case": "restricted_resource", "decision": auth["decision"],
            "source": chain["resource"]["source_url"], "outcome": chain["outcome"]["outcome_state"]}


def docker(*args, timeout=30, stdin=None):
    return subprocess.run(["docker", *args], input=stdin, capture_output=True, text=True,
                          timeout=timeout, check=True).stdout.strip()


def run(models, model):
    evidence = packet()
    prompt = ("Read this synthetic broker record. Return only a JSON object with one field "
              "decision containing the exact recorded decision.\n" + json.dumps(evidence, sort_keys=True))
    receipt = {"case": evidence["case"], "source": evidence["source"], "model": model,
               "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "authority_effect": "NONE",
               "status": "failed", "stage": "preflight"}
    name = "unit-zero-review-" + uuid.uuid4().hex
    launched = False
    try:
        endpoint = os.environ.get("DOCKER_HOST") or docker("context", "inspect", "--format",
                                                            "{{.Endpoints.docker.Host}}")
        if not endpoint.startswith("unix://") or os.environ.get("DOCKER_CONTEXT") and os.environ.get("DOCKER_HOST"):
            raise ValueError("local Docker socket required")
        models = models.resolve(strict=True)
        if not (models / "manifests").is_dir() or not (models / "blobs").is_dir() or "," in str(models):
            raise ValueError("expected Ollama models directory")
        image = docker("image", "inspect", "ollama/ollama:latest", "--format", "{{.Id}}")
        receipt.update(image=image, stage="launch")
        launched = True
        docker("run", "-d", "--pull=never", "--name", name, "--network", "none", "--cap-drop", "ALL",
               "--security-opt", "no-new-privileges", "--read-only", "--tmpfs", "/tmp",
               "--tmpfs", "/root/.ollama", "--mount",
               f"type=bind,src={models},dst=/root/.ollama/models,readonly", image, "serve")
        receipt["stage"] = "load_model"
        for attempt in range(20):
            try:
                docker("exec", name, "ollama", "show", model)
                break
            except subprocess.CalledProcessError:
                if attempt == 19:
                    raise
                time.sleep(1)
        receipt["stage"] = "inference"
        answer = docker("exec", "-i", name, "ollama", "run", model, "--format", "json",
                        stdin=prompt, timeout=240)
        receipt["response_sha256"] = hashlib.sha256(answer.encode()).hexdigest()
        receipt["stage"] = "compare"
        match = json.loads(answer) == {"decision": evidence["decision"]}
        receipt["status"] = "matched" if match else "mismatch"
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        receipt["error"] = type(exc).__name__
    finally:
        if launched:
            try:
                docker("rm", "-f", name)
                receipt["cleanup"] = "removed"
            except (OSError, subprocess.SubprocessError):
                receipt.update(status="failed", cleanup="unconfirmed", container=name)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True, help="existing Ollama models directory")
    parser.add_argument("--model", choices=("phi:latest", "mistral:latest"), default="phi:latest")
    args = parser.parse_args()
    result = run(args.models, args.model)
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result["status"] == "matched" else 1)
