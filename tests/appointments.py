"""This test creates records. Use only the dedicated local QA database."""

import os
import time
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

base = os.environ.get("QA_URL", "http://127.0.0.1:8774")
out = Path("docs/workflows")
out.mkdir(exist_ok=True)
expect.set_options(timeout=30000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "msedge"))
    for w, h in [(1440, 960), (390, 844)]:
        staff = browser.new_page(viewport=dict(width=w, height=h))
        candidate = browser.new_page(viewport=dict(width=w, height=h))
        staff.goto(base)
        staff.locator("[data-role=employer]").click()
        staff.locator("#login button.primary").click()
        staff.locator(".shell[data-page=home] h1").wait_for()
        vacancy = staff.locator('tbody a[href^="#job/"]').first
        job_id = vacancy.get_attribute("href").split("/")[1]
        person = "Nour El Fassi" if w == 1440 else "Hamza Bennis"
        res = candidate.request.post(
            base + "/api/v1/auth/register",
            data={
                "name": person,
                "email": str(time.time_ns()) + "@example.test",
                "password": "Essai-local-2026",
            },
        )
        assert res.ok, res.text()
        jid = res.json()["candidate_id"]
        result = candidate.request.put(
            base + f"/api/v1/candidates/{jid}",
            data={
                "title": "Technicien de maintenance",
                "city": "Rabat",
                "experience": 30,
                "education": 2,
                "skills": ["Hydraulique", "Câblage", "Diagnostic", "GMAO"],
                "languages": ["Français", "Arabe"],
                "description": "Maintenance et diagnostic des pannes.",
            },
        )
        assert result.ok, result.text()
        app = candidate.request.post(base + "/api/v1/jobs/" + job_id + "/apply")
        assert app.ok, app.text()
        aid = app.json()["id"]
        staff.locator('a[href="#applications?job_id=' + job_id + '"]').first.click()
        staff.locator('.registry a[href^="#application/' + str(aid) + '?"]').click()
        staff.locator("#stage select").select_option("Entretien prévu")
        staff.locator("[name=appointment]").fill(
            (date.today() + timedelta(days=5)).isoformat() + "T10:30"
        )
        staff.locator("[name=location]").fill("Agence de Rabat Agdal, accueil, salle 2")
        staff.locator("#stage button").click()
        staff.get_by_role("button", name="Confirmer").click()
        expect(staff.locator(".appointment")).to_contain_text("10:30")
        expect(staff.locator(".case-history li")).to_have_count(2)
        candidate.goto(base)
        expect(candidate.locator(".agenda")).to_contain_text("10:30")
        candidate.locator(".agenda a").first.click()
        expect(candidate.locator(".appointment")).to_contain_text("Agence de Rabat")
        expect(candidate.locator("#stage")).to_have_count(0)
        for key, p in [("entretien", staff), ("suivi", candidate)]:
            p.locator(".case-history summary").click()
            p.evaluate("document.fonts.ready")
            p.locator("#notice").wait_for(state="hidden")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            p.screenshot(path=out / f"{key}-{w}.png", full_page=True)
            p.close()
        print("Entretien", w, "OK", flush=True)
    browser.close()
