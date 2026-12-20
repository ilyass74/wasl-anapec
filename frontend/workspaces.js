import { jobGrid, savedJobs } from "./discovery.js";
export async function candidateDesk(user, overview, ui) {
  const { api, header, esc, btn, queueRow, empty } = ui,
    id = user.candidate_id;
  const [person, offers, saved] = await Promise.all([
    api("/candidates/" + id),
    api(`/candidates/${id}/recommendations?limit=3`),
    savedJobs(api),
  ]);
  const fields = [
    ["Métier recherché", person.title],
    ["Ville souhaitée", person.city],
    ["Compétences", person.skills.length],
    ["Langues", person.languages.length],
    ["Expérience", person.experience != null],
    ["Formation", person.education != null],
  ];
  const missing = fields
    .filter(([, filled]) => !filled)
    .map(([label]) => label);
  const isNew = missing.length === fields.length;
  const recommendations = isNew
    ? (await api("/jobs?limit=3")).items
    : offers.items;
  return (
    header(
      "Parcours candidat",
      "Mon espace emploi",
      person.name,
      btn("Rechercher une offre", "#jobs", "primary"),
    ) +
    `${ui.agenda}<section class="profile-strip"><div><p class="overline">Mon dossier professionnel</p><h2>${missing.length ? "Profil à compléter" : esc(person.title)}</h2><p>${missing.length ? "À renseigner : " + esc(missing.join(", ").toLowerCase()) + "." : esc(person.city) + " · " + person.skills.length + " compétences déclarées"}</p></div>${btn(missing.length ? "Compléter mon profil" : "Modifier mon profil", "#profile/" + id, "btn")}</section>
    <section class="discover"><div class="sectitle"><h2>${isNew ? "Offres récentes" : "Offres pour mon profil"}</h2>${btn("Tout voir", isNew ? "#jobs" : "#recommend/" + id, "linkbtn")}</div>
    ${jobGrid(recommendations, ui, { saved, source: "home", candidateId: isNew ? null : id })}</section>
    <section class="follow"><div class="sectitle"><h2>Mes candidatures</h2>${btn("Consulter mon suivi", "#applications", "linkbtn")}</div>${overview.recent.slice(0, 3).map(queueRow).join("") || empty("Aucune candidature transmise.")}</section>`
  );
}
export async function employerDesk(user, overview, ui) {
  const { api, header, esc, btn, table, queueRow, empty, badge } = ui;
  const [company, jobs] = await Promise.all([
    api("/companies/" + user.company_id),
    api("/jobs?limit=8&status=Ouverte"),
  ]);
  return (
    header(
      "Espace recruteur",
      "Suivi du recrutement",
      company.name,
      btn("Publier une offre", "#newjob", "primary"),
    ) +
    `${ui.agenda}<section class="panel"><div class="sectitle"><h2>Postes à pourvoir</h2>${btn("Gérer les offres", "#jobs", "linkbtn")}</div>${table(
      [
        "Intitulé",
        "Ville",
        "Contrat",
        "Date limite",
        "Candidatures",
        "Profils",
      ],
      jobs.items
        .filter((j) => j.status === "Ouverte")
        .map((j) => [
          btn(esc(j.title), "#job/" + j.id, "textlink"),
          esc(j.city),
          esc(j.contract),
          j.deadline ? ui.date(j.deadline) : "Non fixée",
          btn(
            j.applications === 1
              ? "1 candidature"
              : (j.applications ?? 0) + " candidatures",
            "#applications?job_id=" + j.id,
            "textlink",
          ),
          btn("Examiner les profils", "#rank/" + j.id, "textlink"),
        ]),
    )}</section><div class="board following"><section class="panel"><div class="sectitle"><h2>Dernières candidatures</h2>${btn("Tout voir", "#applications", "linkbtn")}</div>${overview.recent.map(queueRow).join("") || empty("Aucune candidature reçue.")}</section><aside class="panel pipeline"><h2>À suivre</h2><a class="taskline" href="#applications?status=${encodeURIComponent("À examiner")}"><b>${overview.statuses["À examiner"] || 0}</b> ${overview.statuses["À examiner"] === 1 ? "candidature à examiner" : "candidatures à examiner"}</a><a class="taskline" href="#applications?status=${encodeURIComponent("Entretien prévu")}"><b>${overview.statuses["Entretien prévu"] || 0}</b> ${overview.statuses["Entretien prévu"] === 1 ? "entretien prévu" : "entretiens prévus"}</a>${btn("Consulter les avis", "#decisions", "linkbtn")}</aside></div>`
  );
}
