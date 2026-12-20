"""Recette de l’export filtré et du retour au dossier sur une base de démonstration."""

import csv
import os

from playwright.sync_api import expect, sync_playwright

base = os.getenv("QA_URL", "http://127.0.0.1:8766")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "msedge"))
    for width in (1440, 390):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.goto(base)
        page.get_by_role("button", name="Accéder à mon espace").click()
        page.get_by_role("link", name="Tout voir", exact=True).click()
        page.get_by_label("Statut", exact=True).select_option("Entretien prévu")
        page.get_by_role("button", name="Filtrer").click()
        with page.expect_download() as download:
            page.get_by_role("link", name="Exporter les résultats").click()
        with download.value.path().open(encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream, delimiter=";"))
        assert rows and all(r["Statut"] == "Entretien prévu" for r in rows)
        previous = page.url
        page.locator("tbody a").first.click()
        page.get_by_text("Comment lire le score ?").click()
        expect(page.locator(".factor")).to_have_count(6)
        page.get_by_role("link", name="Registre des candidatures").click()
        expect(page).to_have_url(previous)
        expect(page.get_by_label("Statut", exact=True)).to_have_value("Entretien prévu")
        page.close()
    browser.close()
print("Export, explication et navigation validés aux deux largeurs.")
