"use strict";

const { createHash, createPrivateKey, sign } = require("node:crypto");
const fs = require("node:fs");
const http = require("node:http");
const https = require("node:https");
const os = require("node:os");
const path = require("node:path");

const config = JSON.parse(fs.readFileSync(path.join(__dirname, "observer.json"), "utf8"));
const key = createPrivateKey(fs.readFileSync(path.join(__dirname, "status-signing.pem")));
const canonical = (value) => JSON.stringify(value, Object.keys(value).sort());
const now = () => Math.floor(Date.now() / 1000);

function localHealth() {
    return new Promise((resolve) => {
        const request = http.get("http://127.0.0.1:8788/health", (response) => {
            let body = "";
            response.setEncoding("utf8");
            response.on("data", (chunk) => {
                body += chunk;
                if (body.length > 16384) response.destroy();
            });
            response.on("error", () => resolve("UNAVAILABLE"));
            response.on("end", () => {
                try {
                    const device = JSON.parse(body).device;
                    resolve(response.statusCode === 200 && typeof device === "string" &&
                            device.length > 0 && device !== "UNKNOWN" ? "HEALTHY" : "UNAVAILABLE");
                } catch {
                    resolve("UNAVAILABLE");
                }
            });
        });
        request.setTimeout(4000, () => request.destroy());
        request.on("error", () => resolve("UNAVAILABLE"));
    });
}

function post(receipt, plan) {
    const domain = plan ? "humanaios.nursery.inactivity.v1" : "humanaios.nursery.status.v1";
    const signature = sign(null, Buffer.from(domain + "\n" + canonical(receipt)), key).toString("hex");
    const body = JSON.stringify({ receipt, signature });
    const endpoint = new URL(plan ? "/v1/inactivity" : "/v1/receipts", config.observer_url);
    if (endpoint.protocol !== "https:" || endpoint.username || endpoint.password) {
        throw Error("observer HTTPS URL required");
    }
    return new Promise((resolve, reject) => {
        const request = https.request(endpoint, {
            method: "POST",
            headers: {
                "Authorization": "Bearer " + config.ingest_token,
                "Content-Type": "application/json",
                "Content-Length": Buffer.byteLength(body),
            },
        }, (response) => {
            response.resume();
            response.on("end", () => {
                if (![200, 201].includes(response.statusCode)) {
                    reject(Error("observer rejected request with HTTP " + response.statusCode));
                } else {
                    resolve(response.statusCode);
                }
            });
            response.on("error", reject);
        });
        request.setTimeout(8000, () => request.destroy(Error("observer request timed out")));
        request.on("error", reject);
        request.end(body);
    });
}

async function main() {
    const [action, starts, ends] = process.argv.slice(2);
    const identity = { audience: config.audience, device: config.device };
    if (action === "plan") {
        const starts_at = Number(starts);
        const ends_at = Number(ends);
        if (!Number.isSafeInteger(starts_at) || !Number.isSafeInteger(ends_at) ||
            starts_at < now() || ends_at <= starts_at || ends_at - starts_at > 86400) {
            throw Error("provide future start and end epoch seconds for a window of at most 24 hours");
        }
        console.log("planned inactivity HTTP " + await post({ ...identity, starts_at, ends_at }, true));
        return;
    }
    if (action !== undefined) throw Error("unknown observer action");
    const source_status = await localHealth();
    const observed_at = now();
    let boot = "";
    try {
        boot = fs.readFileSync(path.join(os.homedir(), "HumanAIOS", "local-deployment",
            "nursery-handoff-e2", "state.json"), "utf8").slice(0, 16384);
    } catch (error) {
        if (error.code !== "ENOENT") throw error;
    }
    const evidence_sha256 = createHash("sha256")
        .update(canonical({ ...identity, observed_at, source_status })).update("\n").update(boot).digest("hex");
    console.log("signed status HTTP " + await post({ ...identity, observed_at, source_status, evidence_sha256 }, false));
}

main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
});
