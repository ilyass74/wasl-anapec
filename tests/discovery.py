"""Tester la navigation et les favoris avec la base isolée de démonstration."""

import os

from playwright.sync_api import expect, sync_playwright

base = os.getenv("QA_URL", "http://127.0.0.1:8766")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "msedge"))
    for width in (1440, 390):
        p = browser.new_page(viewport={"width": width, "height": 900})
        p.set_default_timeout(30000)

        def login(role):
            p.goto(base)
            p.get_by_role("button", name=role, exact=True).click()
            p.locator("#login .primary").click()
            p.locator(".shell[data-page=home] h1").wait_for()

        login("Candidat")
        p.get_by_role("link", name="Rechercher une offre").click()
        p.locator("#filters [name=q]").fill("Gestionnaire")
        p.locator("#filters button").click()
        expect(p).to_have_url(base + "/#jobs?q=Gestionnaire")
        expect(p.locator(".filtertag")).to_contain_text("Gestionnaire")
        offer = p.locator("article.vacancy").filter(has_text="Gestionnaire").first
        expect(offer).to_be_visible()
        fav = offer.locator(".bookmark")
        initial = fav.get_attribute("aria-pressed")
        fav.click()
        expect(fav).to_have_attribute(
            "aria-pressed", "false" if initial == "true" else "true"
        )
        offer.locator("h3 a").click()
        p.locator(".feature-photo").wait_for()
        p.locator(".back").click()
        expect(p.locator("#filters [name=q]")).to_have_value("Gestionnaire")
        expect(fav).to_have_attribute(
            "aria-pressed", "false" if initial == "true" else "true"
        )
        fav.click()
        expect(fav).to_have_attribute("aria-pressed", initial)
        p.goto(base + "/#home")
        p.locator(".discover .insight").first.click()
        expect(p.locator(".factor")).to_have_count(6)
        p.close()
        print("Favoris, recherche et analyse", width, flush=True)
    browser.close()
