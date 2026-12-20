"""Parcours utilisateur et captures, à exécuter sur une base de test dédiée."""

import os
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

base = os.environ.get("QA_URL", "http://127.0.0.1:8766")
out = Path("docs/screenshots")
out.mkdir(parents=True, exist_ok=True)
errors = []
stamp = str(time.time_ns())[-9:]
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel=os.environ.get("BROWSER_CHANNEL", "msedge"), headless=True
    )
    for width, height, device in [(1440, 960, "desktop"), (390, 844, "mobile")]:
        ctx = browser.new_context(
            viewport={"width": width, "height": height}, locale="fr-FR"
        )
        p = ctx.new_page()
        p.set_default_timeout(15000)
        p.on("pageerror", lambda err: errors.append(str(err)))

        def shot(name):
            p.evaluate("document.querySelector('#notice').textContent=''")
            p.screenshot(path=out / f"{device}-{name}.png", animations="disabled")
            assert p.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), name

        def visit(route, title):
            p.goto(base + "/#" + route)
            expect(
                p.get_by_role("heading", name=title, exact=True).first
            ).to_be_visible()

        def login(role, name):
            p.goto(base)
            p.get_by_role("button", name=role, exact=True).click()
            p.get_by_role("button", name="Accéder à mon espace").click()
            expect(p.get_by_role("heading", name=name, exact=True)).to_be_visible()

        def logout():
            if device == "mobile":
                p.get_by_role("button", name="Ouvrir la navigation").click()
            p.get_by_role("button", name="Se déconnecter").click()
            expect(p.locator("#login")).to_be_visible()

        p.goto(base)
        p.locator("#login").wait_for()
        p.evaluate("document.fonts.ready")
        p.evaluate(
            """async () => {
            const img = new Image();
            const portrait = document.querySelector('.portrait');
                img.src = getComputedStyle(portrait).backgroundImage.slice(5,-2);
            await img.decode();
        }"""
        )
        shot("connexion")
        login("Conseiller", "Bureau du conseiller")
        shot("bureau")
        p.get_by_role("link", name="Tout voir").click()
        expect(p.locator("table")).to_be_visible()
        shot("registre")
        p.get_by_label("Statut", exact=True).select_option("Entretien prévu")
        p.get_by_role("button", name="Filtrer").click()
        expect(p).to_have_url(__import__("re").compile("status="))
        p.locator("tbody a").first.click()
        expect(p.get_by_role("heading", name="Analyse par critère")).to_be_visible()
        shot("candidature")
        p.get_by_role("button", name="Consigner l’avis").click()
        expect(p.get_by_role("status")).to_contain_text("Avis consigné")
        visit("candidates", "Candidats")
        shot("candidats")
        p.locator("tbody a").first.click()
        expect(p.locator("#profile")).to_be_visible()
        shot("profil")
        p.get_by_role("link", name="Offres recommandées").click()
        expect(p.locator("tbody a").first).to_be_visible()
        shot("recommandations")
        visit("jobs", "Offres d’emploi")
        shot("offres")
        p.locator("tbody a").first.click()
        expect(p.get_by_role("heading", name="Missions")).to_be_visible()
        shot("offre")
        p.get_by_role("link", name="Profils recommandés").click()
        expect(p.get_by_role("heading", name="Profils recommandés")).to_be_visible()
        shot("classement")
        p.get_by_role("button", name="Comparer").click()
        expect(p.get_by_text("Comparaison des profils", exact=True)).to_be_visible()
        shot("comparaison")
        visit("decisions", "Avis consignés")
        shot("avis")
        visit("companies", "Employeurs")
        shot("employeurs")
        p.locator("tbody a").first.click()
        expect(p.get_by_text("Fiche employeur", exact=True)).to_be_visible()
        shot("entreprise")
        visit("audit", "Journal d’activité")
        shot("journal")
        logout()
        login("Administration", "Supervision")
        visit("accounts", "Gestion des accès")
        shot("acces")
        visit("operations", "Exploitation")
        shot("exploitation")
        visit("config", "Pondération du rapprochement")
        shot("ponderations")
        p.get_by_role("button", name="Appliquer la pondération").click()
        p.get_by_role("button", name="Confirmer").click()
        expect(p.locator("#notice")).to_contain_text("Nouvelle pondération")
        logout()
        login("Recruteur", "Suivi du recrutement")
        shot("recruteur")
        p.get_by_role("link", name="Publier une offre").click()
        expect(p.locator("#offer")).to_be_visible()
        shot("publication")
        title = (
            "Analyste des opérations logistiques"
            if device == "desktop"
            else "Chargé de planification logistique"
        )
        p.get_by_label("Intitulé du poste").fill(title)
        p.get_by_label("Ville", exact=True).fill("Rabat")
        p.get_by_label("Missions du poste").fill(
            "Suivre les inventaires et analyser les écarts logistiques."
        )
        p.get_by_label("Compétences (").fill("Excel, Inventaire")
        p.get_by_role("button", name="Publier l’offre").click()
        expect(p.get_by_role("heading", name=title)).to_be_visible()
        job = p.url.split("#job/")[1]
        p.get_by_role("link", name="Profils recommandés").click()
        p.get_by_role("button", name="Présélectionner").first.click()
        expect(p.get_by_role("button", name="Retirer", exact=True)).to_be_visible()
        visit("job/" + job, title)
        p.get_by_role("link", name="Modifier", exact=True).click()
        expect(p.locator("#offer")).to_be_visible()
        p.get_by_label("Contrat", exact=True).select_option("CDD")
        p.get_by_role("button", name="Enregistrer").click()
        expect(p.get_by_text("CDD", exact=True)).to_be_visible()
        logout()
        p.get_by_role("button", name="Créer un compte candidat").click()
        p.get_by_label("Nom complet").fill(
            "Mina Lahlou" if device == "desktop" else "Karim Tazi"
        )
        p.get_by_label("Adresse électronique").fill(device + stamp + "@example.test")
        p.get_by_label("Mot de passe").fill("Essai-local-2026")
        p.get_by_role("button", name="Créer mon compte").click()
        expect(p.get_by_role("heading", name="Mon espace emploi")).to_be_visible()
        shot("candidat")
        if device == "mobile":
            p.get_by_role("button", name="Ouvrir la navigation").click()
        p.get_by_role("link", name="Mon profil", exact=True).click()
        p.get_by_text("Ajouter une étape").click()
        p.get_by_label("Poste ou intitulé").fill("Assistant logistique")
        p.get_by_label("Entreprise ou établissement").fill("Noria Services")
        p.get_by_label("Date de début").fill("2024-01-01")
        p.get_by_role("button", name="Ajouter au parcours").click()
        expect(p.get_by_text("Assistant logistique", exact=True)).to_be_visible()
        p.get_by_label("Métier recherché").fill("Analyste logistique")
        p.get_by_label("Compétences (").fill("Excel, Inventaire")
        p.get_by_role("button", name="Enregistrer").click()
        expect(p.get_by_role("status")).to_contain_text("Profil mis")
        visit("job/" + job, title)
        p.get_by_role("button", name="Sauvegarder").click()
        expect(p.get_by_role("button", name="Retirer des favoris")).to_be_visible()
        p.get_by_role("button", name="Postuler").click()
        p.get_by_role("button", name="Annuler").click()
        p.get_by_role("button", name="Postuler").click()
        p.get_by_role("button", name="Transmettre", exact=True).click()
        expect(p.get_by_role("heading", name="Analyse par critère")).to_be_visible()
        application = p.url.split("#")[1]
        logout()
        login("Recruteur", "Suivi du recrutement")
        p.goto(base + "/#" + application)
        p.get_by_label("Statut de la candidature").select_option("Entretien prévu")
        p.get_by_role("button", name="Mettre à jour").click()
        p.get_by_role("button", name="Confirmer").click()
        expect(p.locator(".titleline .tag")).to_have_text("Entretien prévu")
        ctx.close()
    browser.close()
assert not errors, errors
print(
    "Deux parcours complets, quatre rôles, publication, inscription, "
    "candidature, décision et contrôle de largeur validés."
)
