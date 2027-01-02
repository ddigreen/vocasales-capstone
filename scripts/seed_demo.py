"""Loads the demo through the public API, the same way a user would: import, upload, wait, review.

Reviews: for calls with "review": true the demo manager confirms the findings that are in the script
(demo/calls.json) and rejects the others. The remaining calls stay drafts for the live demonstration.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
CALLS = ROOT / ".local" / "demo_calls"


def sign_in(base: str, email: str) -> httpx.Client:
    client = httpx.Client(base_url=base, headers={"X-Requested-With": "vocasales"}, timeout=60)
    client.post("/api/auth/demo-login", json={"email": email}).raise_for_status()
    return client


def seed(base: str) -> None:
    calls = json.loads((ROOT / "demo" / "calls.json").read_text(encoding="utf-8"))["seeded"]
    if not all((CALLS / f"{c['recording_id']}.wav").exists() for c in calls):
        subprocess.run([sys.executable, str(ROOT / "scripts" / "make_demo_calls.py")], check=True)

    manager = sign_in(base, "saule@demo.test")
    with open(ROOT / "demo" / "deals.csv", "rb") as f:
        result = manager.post("/api/deals/import", files={"file": ("deals.csv", f, "text/csv")})
    result.raise_for_status()
    print("deals:", result.json())

    owners = {d["source_key"]: d["representative"] for d in manager.get("/api/deals").json()}
    sellers = {"Arman Seitkali": sign_in(base, "arman@demo.test"), "Dana Omarova": sign_in(base, "dana@demo.test")}
    uploaded = []
    for call in calls:
        with open(CALLS / f"{call['recording_id']}.wav", "rb") as f:
            response = sellers[owners[call["deal_id"]]].post("/api/calls", files={"file": ("call.wav", f, "audio/wav")}, data={
                "deal_id": call["deal_id"], "recording_id": call["recording_id"], "recorded_at": call["recorded_at"],
                "language": call["language"], "consent_ref": "Synthetic speech, no real speaker", "is_synthetic": "true"})
        if response.status_code == 422 and response.json()["detail"]["code"] == "duplicate_recording":
            print(call["recording_id"], "is already loaded")
            continue
        response.raise_for_status()
        uploaded.append((call, response.json()["call_id"]))
        print(call["recording_id"], "queued")

    for call, call_id in uploaded:
        page = wait_until_done(manager, call_id)
        found = [(f["type"], f["category"]) for f in page["findings"]]
        print(f"{call['recording_id']}: {page['status']}, found {found}")
        if call["review"]:
            expected = {tuple(e) for e in call["expected"]}
            for finding in page["findings"]:
                action = "confirm" if (finding["type"], finding["category"]) in expected else "reject"
                manager.patch(f"/api/findings/{finding['finding_id']}",
                              json={"action": action, "expected_revision": finding["revision"]}).raise_for_status()


def wait_until_done(client: httpx.Client, call_id: str, timeout: float = 600) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        page = client.get(f"/api/calls/{call_id}").json()
        if page["status"] in ("completed", "failed"):
            return page
        time.sleep(1)
    sys.exit("The Speech Worker did not finish in time. Is it running?")
