"""Provision an isolated SonarQube Community Build on a disposable CI runner."""

import base64
import json
import os
import secrets
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HOST = "http://127.0.0.1:9000"


def post(endpoint, credential, **params):
    auth = base64.b64encode(f"admin:{credential}".encode()).decode()
    request = Request(
        f"{HOST}/api/{endpoint}",
        data=urlencode(params).encode(),
        headers={"Authorization": f"Basic {auth}"},
    )
    try:
        response = urlopen(request, timeout=20)
    except HTTPError as error:
        if endpoint.startswith("qualitygates/") or endpoint == "projects/create":
            print(endpoint, error.read(1000).decode(errors="replace"))
        raise
    with response:
        return json.loads(response.read() or b"{}")


def wait_ready():
    for _ in range(90):
        try:
            with urlopen(f"{HOST}/api/system/status", timeout=5) as response:
                if json.load(response)["status"] == "UP":
                    return
        except (OSError, json.JSONDecodeError):
            pass
        time.sleep(3)
    raise TimeoutError("SonarQube n’a pas démarré.")


def provision():
    wait_ready()
    initial = "admin"
    password = secrets.token_urlsafe(32) + "aA5!"
    post(
        "users/change_password",
        initial,
        login="admin",
        previousPassword=initial,
        **{"password": password},
    )
    post("projects/create", password, project="wasl", name="WASL", mainBranch="main")
    gate = "WASL CI"
    post("qualitygates/create", password, name=gate)
    for metric, op, limit in [
        ("new_coverage", "LT", 80),
        ("new_duplicated_lines_density", "GT", 3),
        ("new_violations", "GT", 0),
    ]:
        post(
            "qualitygates/create_condition",
            password,
            gateName=gate,
            metric=metric,
            op=op,
            error=limit,
        )
    post("qualitygates/select", password, gateName=gate, projectKey="wasl")
    token = post("user_tokens/generate", password, name="wasl-run")["token"]
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::add-mask::{token}", flush=True)
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf8") as env:
        print(f"SONAR_HOST_URL={HOST}", file=env)
        print(f"SONAR_TOKEN={token}", file=env)


if __name__ == "__main__":
    provision()
