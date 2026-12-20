import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

out = Path("opendesign-handoff/responsive")
out.mkdir(exist_ok=True, parents=True)
base = os.getenv("QA_URL", "http://127.0.0.1:8766")
sizes = [
    (1920, 1080),
    (1440, 900),
    (1366, 768),
    (1024, 768),
    (768, 1024),
    (390, 844),
    (375, 812),
    (360, 800),
]
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.environ.get("BROWSER_CHANNEL", "msedge"))
    for role, routes in {
        "Conseiller": [
            ("home", "Bureau du conseiller"),
            ("applications", "Candidatures"),
            ("application/5", "Analyse par critère"),
            ("candidates", "Candidats"),
            ("profile/1", "Expériences et formation"),
        ],
        "Candidat": [
            ("home", "Mon espace emploi"),
            ("jobs", "Offres d’emploi"),
            ("job/1", "Missions"),
        ],
        "Recruteur": [
            ("home", "Suivi du recrutement"),
            ("newjob", "Publier une offre"),
            ("rank/1", "Profils recommandés"),
        ],
        "Administration": [
            ("home", "Supervision"),
            ("config", "Pondération du rapprochement"),
            ("evaluation", "Évaluation des modèles"),
            ("operations", "Exploitation"),
        ],
    }.items():
        page = browser.new_page()
        page.on("pageerror", lambda err: errors.append(str(err)))

        def review(name):
            for w, h in sizes:
                page.set_viewport_size({"width": w, "height": h})
                page.evaluate("document.fonts.ready")
                diff = page.evaluate("document.documentElement.scrollWidth-innerWidth")
                if diff > 1:
                    errors.append((name, w, diff))
                if w in [1440, 390] or name == "Conseiller-home":
                    page.screenshot(path=out / f"{name}-{w}.png", animations="disabled")

        page.goto(base)
        page.evaluate(
            """async () => {
            await Promise.all(["metiers.png","metiers-b.png","motif.svg","wasl.svg"]
              .map(async file=>{
                const image = new Image();
                image.src="/assets/"+file;
                await image.decode();
            }));
        }"""
        )
        page.locator("#login").wait_for()
        if role == "Conseiller":
            page.evaluate(
                """async () => {
                const img = new Image();
                const portrait = document.querySelector('.portrait');
                img.src = getComputedStyle(portrait).backgroundImage.slice(5,-2);
                await img.decode();
            }"""
            )
            review("connexion")
        page.get_by_role("button", name=role, exact=True).click()
        page.get_by_role("button", name="Accéder à mon espace").click()
        for path, title in routes:
            page.goto(base + "/#" + path)
            expect(
                page.get_by_role("heading", name=title, exact=True).first
            ).to_be_visible(timeout=30000)
            review(role + "-" + path.replace("/", "-"))
        if role == "Administration":
            page.goto(base + "/#config")
            page.locator("#config input").first.fill("20")
            expect(page.locator("#total")).to_contain_text("90 %")
            expect(page.locator("#config button")).to_be_disabled()
            page.goto(base + "/#home")
            page.get_by_role("button", name="Annuler").click()
            expect(page.locator("#config input").first).to_have_value("20")
        page.close()
    browser.close()
print("16 vues x 8 formats", errors)
assert not errors
