import { jobPhoto } from "./discovery.js";

const localTime = new Intl.DateTimeFormat("fr-FR", {
  timeZone: "Africa/Casablanca",
  dateStyle: "medium",
  timeStyle: "short",
});
const instant = (value) => new Date(value.endsWith("Z") ? value : value + "Z");
const stamp = (value) => localTime.format(instant(value));
function formDate(value) {
  if (!value) return "";
  const parts = new Intl.DateTimeFormat("fr-FR", {
    timeZone: "Africa/Casablanca",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(instant(value));
  const t = Object.fromEntries(parts.map((p) => [p.type, p.value]));
  return `${t.year}-${t.month}-${t.day}T${t.hour}:${t.minute}`;
}
const experience = (m) =>
  m === 0
    ? "Débutant accepté"
    : m % 12 === 0
      ? `${m / 12} ${m === 12 ? "an" : "ans"}`
      : `${m} mois`;

export function vacancyDetail(
  j,
  photo,
  backLink,
  user,
  { esc, btn, icon, chips, date },
) {
  const submitted = Boolean(j.application_id);
  const active = j.status === "Ouverte";
  const heading = submitted
    ? "Candidature transmise"
    : active
      ? "Votre candidature"
      : "Offre clôturée";
  const action = submitted
    ? btn(
        "Suivre ma candidature",
        "#application/" + j.application_id,
        "primary",
      )
    : active
      ? `<button class="primary" data-action="apply" data-id="${j.id}">Postuler ${icon("arrow")}</button>`
      : "";
  const text = submitted
    ? "Vous pouvez suivre la réponse de l’employeur dans votre espace."
    : active
      ? "Votre profil professionnel sera transmis à l’employeur après confirmation."
      : "Cette offre n’accepte plus de candidatures.";
  const eligibility = [
    ["Expérience", j.experience == null ? null : experience(j.experience)],
    [
      "Formation",
      j.education == null
        ? null
        : j.education === 0
          ? "Baccalauréat"
          : `Bac +${j.education}`,
    ],
    ["Langues", j.languages.join(", ")],
  ].filter(([, v]) => v);
  return `${backLink}<div class="vacancy-layout"><article class="job-story">
 <header><p class="job-byline">${esc(j.company)} <span>·</span> Réf. ${j.id}</p>
 <h1>${esc(j.title)}</h1><div class="job-facts"><span>${icon("pin")} ${esc(j.city)}</span><span>${icon("jobs")} ${esc(j.contract)}</span><span>${icon("calendar")} Publiée le ${date(j.created)}</span></div></header>
 <div class="feature-photo">${jobPhoto(j.title, j.id, photo)}</div>
 <h2>Missions</h2><p class="job-copy">${esc(j.description)}</p>
 ${j.skills.length ? `<h2>Compétences recherchées</h2>${chips(j.skills)}` : ""}
 ${j.preferred_skills?.length ? `<h3>Atouts supplémentaires</h3>${chips(j.preferred_skills)}` : ""}</article>
 <aside class="apply-aside"><section class="apply-box"><h2>${heading}</h2><p>${text}</p>
 ${j.deadline && active && !submitted ? `<strong>Postulez avant le ${date(j.deadline)}</strong>` : ""}
 <div class="apply-controls">${action}<button class="btn" data-action="save" data-id="${j.id}">${icon("save")}${j.saved ? "Retirer des favoris" : "Sauvegarder"}</button></div>
 ${active && !submitted ? btn("Vérifier mon profil", "#profile/" + user.candidate_id + "?offer=" + j.id, "textlink") : ""}</section>
 <section class="requirements"><h2>Profil recherché</h2>${eligibility.length ? `<dl>${eligibility.map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>` : "<p>Consultez les missions et les compétences indiquées dans l’offre.</p>"}
 ${btn("Comparer avec mon profil " + icon("arrow"), "#match/" + user.candidate_id + "/" + j.id + "?offer=" + j.id, "textlink")}</section></aside></div>`;
}

export function agenda(rows, role, { esc, icon }) {
  if (!rows?.length || role === "admin") return "";
  return `<section class="agenda"><h2>${icon("calendar")} Prochains entretiens</h2>${rows.map((a) => `<a href="#application/${a.id}"><time>${stamp(a.appointment)}</time><span><b>${esc(role === "candidate" ? a.company : a.name)}</b> · ${esc(a.title)}</span><span>${esc(a.location)}</span>${icon("arrow")}</a>`).join("")}</section>`;
}
export function tracking(a, user, { esc, btn, icon, opt, statuses }) {
  const staff = ["employer", "advisor"].includes(user.role);
  const scheduled = a.status === "Entretien prévu";
  const rows = a.history?.length
    ? a.history
    : [{ status: a.status, recorded: a.updated }];
  const history = `<details class="case-history"><summary>Historique de la candidature</summary><ol>${rows.map((r) => `<li><time>${stamp(r.recorded)}</time><b>${esc(r.status)}</b>${r.appointment ? ` · ${stamp(r.appointment)}` : ""}</li>`).join("")}</ol></details>`;
  const appointment = a.appointment
    ? `<div class="appointment">${icon("calendar")}<div><b>Entretien du ${stamp(a.appointment)} · heure du Maroc</b><p>${esc(a.location)}</p></div></div>`
    : scheduled
      ? `<p class="awaiting">Entretien à confirmer · date et lieu en attente</p>`
      : "";
  const form = `<form id="stage" data-id="${a.id}" data-scheduled="${!!a.appointment}" class="stage-form">
 <input type="hidden" name="expected_updated" value="${esc(a.updated)}">
 <label>Statut de la candidature<select aria-label="Statut de la candidature" name="status">${opt(statuses, a.status)}</select></label>
 <fieldset class="slot" ${scheduled ? "" : "hidden disabled"}><legend>Entretien · heure du Maroc</legend>
 <label>Date et heure<input type="datetime-local" name="appointment" value="${formDate(a.appointment)}"></label>
 <label>Lieu ou modalités<input name="location" maxlength="240" placeholder="Adresse, téléphone ou lien de visioconférence" value="${esc(a.location)}"></label>
 <small>Ces informations sont visibles par le candidat. Laissez les deux champs vides si le créneau reste à confirmer.</small></fieldset>
 <button class="primary">Mettre à jour</button><div class="errors" role="alert"></div></form>`;
  return `<section class="case-tools">${appointment}<div class="case-heading"><span>Dernière mise à jour le ${stamp(a.updated)}</span><div>${btn("Voir l’offre", "#job/" + a.job_id, "textlink")} ${staff ? btn("Voir le profil", "#profile/" + a.candidate_id, "textlink") : ""}</div></div>${staff ? form : ""}${history}</section>`;
}
export function stageConfirmation(data, scheduled) {
  if (data.status === "Entretien prévu") {
    data.location = data.location.trim();
    if (!data.appointment) data.appointment = null;
    if (Boolean(data.location) !== Boolean(data.appointment))
      throw Error(
        "Indiquez la date, l’heure et le lieu ou les modalités de l’entretien.",
      );
    if (data.appointment) {
      const [date, hour] = data.appointment.split("T");
      return `Le candidat verra le rendez-vous du ${date.split("-").reverse().join("/")} à ${hour} (heure du Maroc) dans son espace. Aucun courriel ne sera envoyé.`;
    }
  }
  return `${scheduled ? "Le rendez-vous sera retiré de l’agenda. " : ""}Le statut « ${data.status} » sera visible dans le suivi du candidat.`;
}
