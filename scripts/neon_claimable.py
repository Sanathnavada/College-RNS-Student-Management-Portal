"""Manage the explicitly temporary Neon bootstrap project; never print DB credentials."""

import argparse
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "var/neon_claimable/state.json"
API = "https://claimable.neon.tech"


def request(path, *, data=None, token=None, form=False):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    if data is not None:
        headers["Content-Type"] = (
            "application/x-www-form-urlencoded" if form else "application/json"
        )
        data = urlencode(data).encode() if form else json.dumps(data).encode()
    try:
        with urlopen(
            Request(API + path, data=data, headers=headers), timeout=45
        ) as response:
            return json.load(response)
    except HTTPError as error:
        if error.code == 404 and path.endswith("/claim") and data is None:
            return {"state": "not_started", "reconciled": False}
        raise SystemExit(
            f"Neon request failed: HTTP {error.code}. Credentials were not printed."
        ) from None


def save(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state), encoding="utf-8")
    os.chmod(STATE, 0o600)


def run(mode):
    if not STATE.exists():
        if mode != "create-temporary":
            raise SystemExit(
                "No private provisioning state. Use create-temporary only for an explicitly temporary bootstrap."
            )
        state = request(
            "/v1/agent/identity",
            data={
                "type": "anonymous",
                "capabilities": ["postgres"],
                "source": "codex-rns-portal",
                "region_id": "aws-ap-southeast-1",
                "project_name": "rns-college-portal",
            },
        )
        if not state.get("identity_assertion") or not state.get("project", {}).get(
            "id"
        ):
            raise SystemExit("Incomplete provisioning result; stopped.")
        save(state)
    else:
        state = json.loads(STATE.read_text(encoding="utf-8"))
    project = state["project"]
    print("Project:", project["id"])
    print("Temporary project expiry (UTC):", project["expires_at"])
    if state.get("claimed"):
        print(
            "Project was claimed. Use your authenticated Neon account for subsequent management."
        )
        return
    token = request(
        "/v1/oauth2/token",
        data={
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": state["identity_assertion"],
            "resource": API + "/",
        },
        form=True,
    )["access_token"]
    if mode == "create-temporary":
        state["credentials"] = request(
            "/v1/projects/" + project["id"] + "/credentials", token=token
        )
        save(state)
        print(
            "Postgres credentials saved under ignored var; nothing was printed or committed."
        )
    elif mode == "claim":
        print(
            "Claiming rotates database credentials. Update Render DATABASE_URL after accepting the transfer."
        )
        result = request(
            "/v1/projects/" + project["id"] + "/claim", token=token, data={}
        )
        print(
            "Open this URL only when ready to complete the transfer:",
            result["verification_uri_complete"],
        )
        print("Link lifetime (seconds):", result.get("expires_in"))
    else:
        result = request("/v1/projects/" + project["id"] + "/claim", token=token)
        print("Claim status:", result.get("state"))
        if result.get("reconciled"):
            state.pop("identity_assertion", None)
            state.pop("credentials", None)
            state["claimed"] = True
            save(state)
            print(
                "Ownership transferred; obsolete pre-claim credentials removed. Refresh Render's URL from your account."
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=["status", "claim", "create-temporary"],
        default="status",
        nargs="?",
    )
    run(parser.parse_args().mode)
