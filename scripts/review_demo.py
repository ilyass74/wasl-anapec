"""Contrôles visuels sur les comptes locaux préexistants, sans mutation de dossier."""

import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

base = os.getenv("APP_URL", "http://127.0.0.1:8765")
out = Path("docs/screenshots")
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel=os.getenv("BROWSER_CHANNEL", "msedge"), headless=True
    )
    for device, w, h in [("desktop", 1440, 960), ("mobile", 390, 844)]:
        for role, title, name in [
            ("Conseiller", "Bureau du conseiller", "bureau"),
            ("Recruteur", "Suivi du recrutement", "recruteur"),
            ("Candidat", "Mon espace emploi", "candidat"),
            ("Administration", "Supervision", "administration"),
        ]:
            ctx = browser.new_context(
                viewport={"width": w, "height": h}, locale="fr-FR"
            )
            p = ctx.new_page()
            p.set_default_timeout(45000)
            p.goto(base)
            p.evaluate(
                """async () => {
                const files=["wasl.svg", "motif.svg", "metiers.png",
                             "metiers-b.png", "entretien.png"];
                await Promise.all(files.map(async file=>{
                    const i=new Image();i.src="/assets/"+file;await i.decode();
                }));
            }"""
            )
            p.get_by_role("button", name=role, exact=True).click()
            p.get_by_role("button", name="Accéder à mon espace").click()
            expect(p.get_by_role("heading", name=title, exact=True)).to_be_visible(
                timeout=30000
            )
            p.evaluate("document.fonts.ready")
            p.mouse.move(1, 1)

            def capture(key):
                p.evaluate("document.fonts.ready")
                p.screenshot(path=out / f"{device}-{key}.png")
                assert p.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), key

            def visit(route, key, selector="h1"):
                p.goto(base + "/#" + route)
                p.locator(
                    f'[data-page="{route.split("/")[0]}"] main:not([inert]) ' + selector
                ).first.wait_for()
                capture(key)

            capture(name)
            if role == "Administration":
                visit("accounts", "acces")
                visit("operations", "exploitation")
                visit("config", "ponderations")
            if role == "Conseiller":
                visit("candidates", "candidats")
                p.goto(base + "/#jobs")
                p.locator("[data-page=jobs] tbody a").first.wait_for()
                p.locator("tbody a").first.click()
                p.get_by_role("link", name="Profils recommandés").click()
                p.locator("#compare").wait_for()
                capture("classement")
                p.get_by_role("button", name="Comparer").click()
                p.locator("[data-page=compare] table").wait_for()
                capture("comparaison")
                visit("applications", "registre", "tbody a")
                with p.expect_response("**/api/v1/matching/compute") as response:
                    p.locator("tbody a").first.click()
                p.locator(".factor").first.wait_for()
                if os.getenv("EXPECT_MINILM"):
                    assert "minilm" in response.value.json()["model"]
                capture("candidature")
            if role == "Candidat":
                visit("jobs", "offres", ".vacancy")
                p.locator(".vacancy h3 a").first.click()
                p.locator(".feature-photo").wait_for()
                capture("offre")
                p.goto(base + "/#home")
                p.locator(".discover a.linkbtn").click()
                p.locator("[data-page=recommend] .vacancy").first.wait_for()
                capture("recommandations")
            ctx.close()
    browser.close()
print("Quatre espaces et deux largeurs validés sur la démonstration.")
