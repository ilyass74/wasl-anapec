"""Vérification non destructive de la démo sur le port local."""

import http.cookiejar
import json
import os
import urllib.request

base = os.getenv("APP_URL", "http://127.0.0.1:8765")
for role in ["advisor", "candidate", "employer", "admin"]:
    client = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )
    req = urllib.request.Request(
        base + "/api/v1/auth/login",
        data=json.dumps(
            {
                "email": role + "@demo.local",
                "password": os.getenv("DEMO_PASSWORD", "Atelier-Driss-26"),
            }
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    with client.open(req) as r:
        assert json.load(r)["role"] == role
    with client.open(base + "/api/v1/analytics/overview") as r:
        stats = json.load(r)
        assert stats["total"] == sum(stats["statuses"].values())
        print(role, stats["total"])
    with client.open(
        urllib.request.Request(base + "/api/v1/auth/logout", method="POST")
    ) as r:
        assert r.status == 200
