export function careerSection(entries, id, editable, ui) {
  const { esc, table, input, opt, empty } = ui;
  const form = editable
    ? `<details><summary>Ajouter une étape</summary><form id="career" data-id="${id}"><div class="splitform"><label>Nature<select name="kind" aria-label="Nature">${opt(["Expérience", "Diplôme", "Certification"])}</select></label>${input("Poste ou intitulé", "title", "", "text", 'required minlength="2"')}${input("Entreprise ou établissement", "organization", "", "text", 'required minlength="2"')}${input("Date de début", "started", "", "date", "required")}${input("Date de fin", "ended", "", "date")}</div><div class="errors"></div><div class="formfoot"><span class="formnote">Laissez la fin vide si le parcours est en cours.</span><button class="primary">Ajouter au parcours</button></div></form></details>`
    : "";
  const list = entries.length
    ? table(
        ["Intitulé", "Nature", "Organisme", "Période"],
        entries.map((e) => [
          esc(e.title),
          esc(e.kind),
          esc(e.organization),
          esc(e.started) + " – " + esc(e.ended || "En cours"),
        ]),
      )
    : empty("Aucune expérience, formation ou certification déclarée.");
  return `<section class="panel following"><h2>Expériences et formation</h2>${list}${form}</section>`;
}
export function companySection(c, editable, ui) {
  const { esc, input, header, details, back } = ui;
  return (
    back("Répertoire des employeurs", "#companies") +
    header("Fiche employeur", c.name) +
    (editable
      ? `<form id="company" class="panel" data-id="${c.id}"><div class="splitform">${input("Ville du siège", "city", c.city)}${input("Secteur d’activité", "sector", c.sector)}<label class="wide">Activité de l’entreprise<textarea name="activity" maxlength="3000">${esc(c.activity)}</textarea></label></div><div class="errors"></div><div class="formfoot"><span></span><button class="primary">Enregistrer la fiche</button></div></form>`
      : `<section class="panel">${details([
          ["Ville du siège", c.city || "À préciser"],
          ["Secteur", c.sector || "À préciser"],
        ])}<p>${esc(c.activity)}</p></section>`)
  );
}
