import {
  agenda,
  tracking,
  vacancyDetail,
  stageConfirmation,
} from "./casework.js";
import { jobGrid, savedJobs, applicationTabs } from "./discovery.js";
import { signIn, advisorDesk, evaluation, formSections } from "./desk.js";
import { accountsView } from "./accounts.js";
import { candidateDesk, employerDesk } from "./workspaces.js";
import { careerSection, companySection } from "./career.js";
const app = document.querySelector("#app"),
  dialog = document.querySelector("#dialog");
const roleNames = {
  advisor: "Conseiller",
  employer: "Recruteur",
  candidate: "Candidat",
  admin: "Administration",
};
const statuses = [
  "À examiner",
  "En étude",
  "Entretien prévu",
  "Retenue",
  "Clôturée",
];
const paths = {
  pin: "M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 0 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  calendar: "M3 5h18v16H3z M7 3v4 M17 3v4 M3 10h18 M8 15h2 M14 15h2",
  home: "M3 10 12 3l9 7v10H14v-6h-4v6H3Z",
  files: "M3 7h7l2 2h9v11H3z M3 7V4h7l2 3",
  jobs: "M3 7h18v13H3z M8 7V4h8v3 M3 12q9 4 18 0",
  people:
    "M15 20H2q0-7 6.5-7t6.5 7 M8.5 4a3.5 3.5 0 1 0 .1 0 M17 13q5 0 5 6 M16 4q6 1 2 7",
  company:
    "M4 21V3h11v18 M15 10h6v11 M2 21h21 M7 7h2m2 0h1M7 11h2m2 0h1m-5 4h2",
  audit: "M4 11a8 8 0 1 1 2 7 M4 4v7h7 M12 7v6l4 2",
  arrow: "M4 12h15m-5-5 5 5-5 5",
  exit: "M9 4H3v16h6m3-8h9m-5-5 5 5-5 5",
  menu: "M3 6h18M3 12h18M3 18h18",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  settings: "M3 6h18M3 12h18M3 18h18M8 3v6m8 0v6m-7 0v6",
  save: "M6 3h12v18l-6-4-6 4z",
};
const icon = (k) =>
  `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[k]}"/></svg>`;
const brand = `<div class="brand"><img src="/assets/wasl.svg" width="40" height="34" alt="">WASL<span lang="ar" dir="rtl">وصل</span></div>`;

const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const date = (v) =>
  new Intl.DateTimeFormat("fr-MA", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(v.endsWith("Z") ? v : v + "Z"));
const initial = (n) =>
  esc(
    n
      .split(" ")
      .slice(0, 2)
      .map((s) => s[0])
      .join(""),
  );
const badge = (s) =>
  `<span class="tag t${statuses.indexOf(s)}">${esc(s)}</span>`;
const btn = (label, url, kind = "btn") =>
  `<a class="${kind}" href="${esc(url)}">${label}</a>`;
const opt = (values, current) =>
  values
    .map((v) => `<option ${v === current ? "selected" : ""}>${esc(v)}</option>`)
    .join("");
const empty = (msg) => `<p class="empty">${msg}</p>`;
const chips = (xs) =>
  xs.length
    ? `<div class="chips">${xs.map((x) => `<span class="chip">${esc(x)}</span>`).join("")}</div>`
    : empty("Aucune compétence renseignée.");
const header = (eyebrow, title, sub = "", extra = "") =>
  `<div class="titleline"><div><p class="overline">${eyebrow}</p><h1>${esc(title)}</h1>${sub ? `<p>${esc(sub)}</p>` : ""}</div><div class="actions">${extra}</div></div>`;
const back = (label, url) =>
  `<a class="back" href="${esc(url)}">← ${esc(label)}</a>`;
const details = (rows) =>
  `<dl class="details">${rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v ?? "Non renseigné")}</dd></div>`).join("")}</dl>`;
const table = (heads, rows) =>
  rows.length
    ? `<div class="tablewrap" role="region" aria-label="Résultats" tabindex="0"><table><thead><tr>${heads.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((v, i) => `<td data-label="${esc(heads[i])}">${v}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
    : empty("Aucun résultat. Modifiez vos critères de recherche.");
const exportBtn = btn(
  icon("download") + "Exporter le suivi",
  "/api/v1/report.csv",
);
let dirty = false,
  currentHash = location.hash;
let user,
  revision = 0,
  demoRole = "advisor",
  register = false,
  timer;
function notify(message) {
  const n = document.querySelector("#notice");
  n.textContent = message;
  clearTimeout(timer);
  timer = setTimeout(() => (n.textContent = ""), 4500);
}
async function api(path, method = "GET", data) {
  const options = { method };
  if (data instanceof FormData) options.body = data;
  else if (data !== undefined) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(data);
  }
  const r = await fetch("/api/v1" + path, options);
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    if (r.status === 401 && user) {
      user = null;
      loginView();
      notify("Votre session a expiré. Reconnectez-vous.");
    }
    throw Error(
      typeof e.detail === "string"
        ? e.detail
        : "Vérifiez les champs du formulaire.",
    );
  }
  return r.json();
}
function loginView() {
  document.title =
    (register ? "Inscription candidat" : "Connexion") + " · WASL";
  app.innerHTML = signIn(register, demoRole, { brand, roleNames, icon });
}
function navigation() {
  const r = user.role,
    c = user.candidate_id;
  return [
    ["home", "home", r === "candidate" ? "Accueil" : "Vue d’ensemble"],
    ["applications", "files", "Candidatures"],
    ["jobs", "jobs", r === "employer" ? "Mes offres" : "Offres d’emploi"],
    ...(r === "candidate"
      ? [
          [`profile/${c}`, "people", "Mon profil"],
          [`recommend/${c}`, "settings", "Pour moi"],
          ["saved", "save", "Favoris"],
        ]
      : []),
    ...(["advisor", "admin"].includes(r)
      ? [["candidates", "people", "Candidats"]]
      : []),
    ...(r !== "candidate"
      ? [
          [
            "companies",
            "company",
            r === "employer" ? "Mon entreprise" : "Employeurs",
          ],
        ]
      : []),
    ...(["advisor", "employer"].includes(r)
      ? [["decisions", "save", "Avis consignés"]]
      : []),
    ...(r === "admin"
      ? [
          ["operations", "audit", "Exploitation"],
          ["evaluation", "settings", "Qualité du classement"],
          ["accounts", "people", "Gestion des accès"],
          ["config", "settings", "Pondérations"],
        ]
      : []),
    ...(["admin", "advisor"].includes(r)
      ? [["audit", "audit", "Journal d’activité"]]
      : []),
  ];
}
function frame(content, page) {
  const nav = navigation(),
    active =
      {
        application: "applications",
        job: "jobs",
        newjob: "jobs",
        editjob: "jobs",
        rank: "jobs",
        profile:
          user.role === "candidate"
            ? `profile/${user.candidate_id}`
            : "candidates",
        recommend:
          user.role === "candidate"
            ? `recommend/${user.candidate_id}`
            : "candidates",
        compare: "jobs",
        company: "companies",
        match:
          user.role === "candidate" ? `recommend/${user.candidate_id}` : "jobs",
      }[page] || page;
  const links = nav.map(
    ([url, k, label]) =>
      `<a href="#${url}" ${url === active ? 'class="active" aria-current="page"' : ""}>${icon(k)}${label}</a>`,
  );
  app.innerHTML = `<div class="shell ${user.role === "candidate" ? "seeker" : "staff"}" data-page="${esc(page)}"><aside class="rail">${brand}<nav aria-label="Navigation principale"><small>Espace de travail</small>${links.slice(0, 3).join("")}<small>${user.role === "candidate" ? "Mon parcours" : "Gestion"}</small>${links.slice(3).join("")}</nav><div class="identity"><b class="initial">${initial(user.name)}</b><span>${esc(user.name)}<small>${roleNames[user.role]}</small></span><button data-action="logout" aria-label="Se déconnecter">${icon("exit")}</button></div></aside><div class="workspace"><header class="topbar"><button class="menu" data-action="menu" aria-expanded="false" aria-label="Ouvrir la navigation">${icon("menu")}</button><a class="mobile-brand" href="#home" aria-label="WASL · Accueil">${brand}</a><span class="crumb">Espace ${roleNames[user.role].toLowerCase()} <span class="trail">/ &nbsp; ${esc(nav.find(([k]) => k === active)?.[2] || "Rapprochement")}</span></span><span class="demo">Mode démo</span></header><main id="main" tabindex="-1">${content}</main></div></div>`;
  document.title =
    (document.querySelector("h1")?.textContent || "Espace de travail") +
    " · WASL";
}
function queueRow(r) {
  return `<a class="listrow" href="#application/${r.id}"><b class="initial">${initial(r.name)}</b><div class="grow"><strong>${esc(user.role === "candidate" ? r.title : r.name)}</strong><span class="meta">${esc(user.role === "candidate" ? r.company : r.title)} · ${esc(r.city)}</span><time class="activity-date">${date(r.updated)}</time></div>${badge(r.status)}<span class="chev">${icon("arrow")}</span></a>`;
}
async function home() {
  const d = await api("/analytics/overview"),
    r = user.role;
  const ui = {
    api,
    header,
    esc,
    btn,
    table,
    queueRow,
    empty,
    badge,
    icon,
    date,
    agenda: agenda(d.upcoming, r, { esc, icon }),
  };
  if (r === "candidate") return candidateDesk(user, d, ui);
  if (r === "employer") return employerDesk(user, d, ui);
  if (r === "advisor")
    return advisorDesk(d, route().query.get("tab") || "recent", {
      agenda: ui.agenda,
      api,
      header,
      btn,
      esc,
      initial,
      badge,
      icon,
      date,
      exportBtn,
      statuses,
    });
  const [ops, cfg] = await Promise.all([
    api("/admin/operations"),
    api("/admin/config"),
  ]);
  return (
    header(
      "Administration",
      "Supervision",
      "Moteur actif · " + ops.model,
      exportBtn,
    ) +
    `<section class="summaryline">${[
      ["Candidatures", d.total, "applications"],
      ["Comptes", ops.users.length, "accounts"],
      ["Pondération", "V" + cfg.id, "config"],
    ]
      .map(
        ([label, value, path]) =>
          `<a href="#${path}"><div><small>${label}</small><strong>${value}</strong></div>${icon("arrow")}</a>`,
      )
      .join("")}</section>
  <div class="desk-grid"><div class="side-stack"><section class="panel"><div class="sectitle"><h2>Derniers traitements</h2>${btn("Exploitation", "#operations", "linkbtn")}</div>
  ${
    ops.runs.length
      ? table(
          ["Début (UTC)", "État", "Dossiers examinés", "Incomplets"],
          ops.runs
            .slice(0, 5)
            .map((r) => [
              date(r.started) + " · " + esc(r.started.slice(11, 16)),
              esc(r.state),
              r.report?.examines ?? "—",
              r.report?.profils_ou_offres_incomplets ?? "—",
            ]),
        )
      : empty("Aucun traitement enregistré.")
  }</section>
  <section class="panel"><div class="sectitle"><h2>Accès par espace</h2>${btn("Gérer les accès", "#accounts", "linkbtn")}</div>${table(
    ["Espace", "Comptes"],
    Object.entries(roleNames).map(([key, label]) => [
      label,
      ops.users.filter((u) => u.role === key).length,
    ]),
  )}</section></div>
  <aside class="side-stack"><section class="panel"><h2>Rapprochement</h2>${btn("Évaluation des modèles", "#evaluation", "linkbtn")}${btn("Modifier les pondérations", "#config", "linkbtn")}</section><section class="panel"><h2>Traçabilité</h2>${btn("Consulter le journal", "#audit", "linkbtn")}</section></aside></div>`
  );
}
function route() {
  const [p, s] = (location.hash.slice(1) || "home").split("?");
  return { parts: p.split("/"), query: new URLSearchParams(s) };
}
function change(page, params) {
  const s = params.toString();
  return "#" + page + (s ? "?" + s : "");
}
function pages(page, q, d) {
  const off = Number(q.get("offset") || 0),
    n = 25;
  function link(o, l) {
    const p = new URLSearchParams(q);
    p.set("offset", o);
    return btn(l, change(page, p));
  }
  return `<div class="pagination"><span>${d.total ? `${off + 1}–${Math.min(off + n, d.total)} sur ${d.total}` : "0 résultat"}</span><div class="actions">${off ? link(Math.max(0, off - n), "Précédent") : ""}${off + n < d.total ? link(off + n, "Suivant") : ""}</div></div>`;
}
async function registry(page, q) {
  const apps = page === "applications",
    people = page === "candidates",
    saved = page === "saved";
  const p = new URLSearchParams(q);
  if (saved) p.set("saved", "true");
  const showCards = user.role === "candidate" && (saved || page === "jobs");
  const [d, refs, bookmarks] = await Promise.all([
    api("/" + (saved ? "jobs" : page) + "?" + p),
    api("/references"),
    showCards && !saved ? savedJobs(api) : null,
  ]);
  const name = apps
    ? "Candidatures"
    : people
      ? "Candidats"
      : saved
        ? "Offres sauvegardées"
        : "Offres d’emploi";
  const overview = d.counts
    ? {
        statuses: d.counts,
        total: Object.values(d.counts).reduce((sum, n) => sum + n, 0),
      }
    : null;
  const jobId = apps && /^\d+$/.test(q.get("job_id")) ? q.get("job_id") : null;
  const applied = [...q].filter(
    ([k, v]) => ["q", "city", "region", "status", "job_id"].includes(k) && v,
  );
  const filters = applied
    .map(([key, v]) => {
      const next = new URLSearchParams(q);
      next.delete(key);
      next.delete("offset");
      return btn(
        (key === "job_id" ? "Offre n° " : "") + esc(v) + " ×",
        change(page, next),
        "filtertag",
      );
    })
    .join("");
  const rows = showCards
    ? []
    : d.items.map((r) =>
        apps
          ? [
              btn(
                user.role === "candidate"
                  ? esc(r.title)
                  : `<span class="person-link"><b class="initial">${initial(r.name)}</b>${esc(r.name)}</span>`,
                "#application/" + r.id + "?" + q,
                "textlink",
              ),
              esc(user.role === "candidate" ? r.company : r.title) +
                (user.role === "candidate"
                  ? ""
                  : `<small class="subcell">${esc(r.company)}</small>`),
              esc(r.city) +
                `<small class="subcell">${esc(refs.regions[r.city])}</small>`,
              badge(r.status),
              date(r.updated),
            ]
          : people
            ? [
                btn(
                  `<span class="person-link"><b class="initial">${initial(r.name)}</b>${esc(r.name)}</span>`,
                  "#profile/" + r.id,
                  "textlink",
                ),
                esc(r.title) || "À compléter",
                esc(r.city) || "—",
                r.skills.length,
              ]
            : [
                btn(esc(r.title), "#job/" + r.id, "textlink"),
                esc(r.company),
                esc(r.city),
                esc(r.contract),
                badge(r.status),
              ],
      );
  return (
    header(
      user.role === "candidate"
        ? apps
          ? "Suivi de mes démarches"
          : "Recherche d’emploi"
        : "Registre",
      name,
      "",
      apps && user.role !== "candidate"
        ? btn(
            icon("download") +
              (q.size ? "Exporter les résultats" : "Exporter le suivi"),
            "/api/v1/report.csv?" + q,
            "primary",
          )
        : page === "jobs" && user.role === "employer"
          ? btn("Publier une offre", "#newjob", "primary")
          : "",
    ) +
    `<section class="registry">${apps ? applicationTabs(q, statuses, overview) : ""}<form class="filters" id="filters">${jobId ? `<input type="hidden" name="job_id" value="${jobId}">` : ""}<label>Recherche<input name="q" placeholder="${apps ? "Nom ou poste" : people ? "Nom ou métier" : "Intitulé du poste"}" value="${esc(q.get("q"))}"></label><label>Ville<input name="city" placeholder="Toutes les villes" value="${esc(q.get("city"))}"></label><label>Région<select name="region" aria-label="Région"><option value="">Toutes les régions</option>${opt([...new Set(Object.values(refs.regions))].sort((a, b) => a.localeCompare(b, "fr-MA")), q.get("region"))}</select></label>${apps ? `<label>Statut<select aria-label="Statut" name="status"><option value="">Tous les statuts</option>${opt(statuses, q.get("status"))}</select></label>` : page === "jobs" && user.role !== "candidate" ? `<label>Statut<select name="status" aria-label="Statut"><option value="">Tous les statuts</option>${opt(["Ouverte", "Clôturée"], q.get("status"))}</select></label>` : ""}<button class="primary">Filtrer</button>${q.size ? btn("Réinitialiser", "#" + page) : ""}</form><div class="applied"><b>${d.total} résultat${d.total === 1 ? "" : "s"}</b>${filters}</div>${showCards ? jobGrid(d.items, { esc, icon }, { saved: saved ? new Set(d.items.map((r) => r.id)) : bookmarks, source: page, query: q.toString() }) : table(apps ? [user.role === "candidate" ? "Poste" : "Candidat", user.role === "candidate" ? "Entreprise" : "Poste", "Ville", "Statut", "Mis à jour"] : people ? ["Nom", "Métier", "Ville", "Compétences"] : ["Poste", "Entreprise", "Ville", "Contrat", "Statut"], rows)}${pages(page, q, d)}</section>`
  );
}
const input = (label, name, value = "", type = "text", props = "") =>
  `<label>${label}<input type="${type}" name="${name}" value="${esc(value)}" ${props}></label>`;
function editForm(obj, isJob) {
  return `<form id="${isJob ? "offer" : "profile"}" data-id="${obj.id || ""}" class="panel"><div class="splitform">${input(isJob ? "Intitulé du poste" : "Métier recherché", "title", obj.title, "text", isJob ? 'required minlength="3" maxlength="160"' : 'maxlength="160"')}${input("Ville", "city", obj.city, "text", isJob ? "required" : "")}${input("Expérience en mois", "experience", obj.experience, "number", 'min="0" max="720"')}${input("Formation (années après le bac)", "education", obj.education, "number", 'min="0" max="12"')}${input("Compétences (séparées par des virgules)", "skills", obj.skills?.join(", "))}${input("Langues (séparées par des virgules)", "languages", obj.languages?.join(", "))}${isJob ? input("Compétences souhaitées en complément", "preferred_skills", obj.preferred_skills?.join(", ")) + input("Date limite de candidature", "deadline", obj.deadline?.slice(0, 10), "date") + `<label>Contrat<select aria-label="Contrat" name="contract">${opt(["CDI", "CDD", "Insertion", "Stage"], obj.contract)}</select></label><label>Statut<select aria-label="Statut" name="status">${opt(["Ouverte", "Clôturée"], obj.status)}</select></label>` : ""}<label class="wide">${isJob ? "Missions du poste" : "Parcours professionnel"}<textarea name="description" maxlength="5000" ${isJob ? 'required minlength="12"' : ""}>${esc(obj.description)}</textarea></label></div><div class="errors" role="alert"></div><div class="formfoot"><span class="formnote">${isJob ? "Visible dans les offres dès publication." : "Les recommandations tiennent compte du profil enregistré."}</span><button class="primary">${isJob && !obj.id ? "Publier l’offre" : "Enregistrer"}</button></div></form>`;
}
function completion(c) {
  const fields = [
    c.title,
    c.city,
    c.skills.length,
    c.languages.length,
    c.experience != null,
    c.education != null,
  ];
  const n = fields.filter(Boolean).length;
  return `<div class="completeness"><strong>${n} rubriques sur 6 renseignées</strong><progress value="${n}" max="6" aria-label="Complétude du dossier"></progress></div>`;
}
async function profile(id) {
  const [c, entries] = await Promise.all([
    api("/candidates/" + id),
    api("/candidates/" + id + "/career"),
  ]);
  const origin = route().query.get("offer");
  return (
    (origin && /^\d+$/.test(origin)
      ? back("Retour à l’offre", "#job/" + origin)
      : "") +
    header(
      "Dossier candidat",
      c.name,
      c.title || "Profil à compléter",
      btn("Offres recommandées", "#recommend/" + id, "primary"),
    ) +
    completion(c) +
    (user.role === "candidate"
      ? `<form class="panel filters" id="cv"><label>Importer le texte d’un CV (PDF, 2 Mo maximum)<input required type="file" name="file" accept="application/pdf"></label><button class="btn">Lire le CV</button><div class="errors"></div></form>`
      : "") +
    (user.role === "admin"
      ? details([
          ["Métier", c.title],
          ["Ville", c.city],
        ]) + chips(c.skills)
      : editForm(c, false)) +
    careerSection(entries, c.id, user.role !== "admin", {
      esc,
      table,
      input,
      opt,
      empty,
    })
  );
}
async function job(id) {
  const backQuery = route().query;
  const origin = backQuery.get("from");
  const photo = backQuery.get("photo");
  backQuery.delete("photo");
  backQuery.delete("from");
  const previous = {
    saved: "Offres sauvegardées",
    recommend: "Offres recommandées",
    home: "Mon espace emploi",
    jobs: "Offres d’emploi",
  };
  const j = await api("/jobs/" + id),
    candidate = user.role === "candidate";
  if (candidate) {
    const link = Object.hasOwn(previous, origin)
      ? back(
          previous[origin],
          change(
            origin === "recommend" ? "recommend/" + user.candidate_id : origin,
            backQuery,
          ),
        )
      : back("Offres d’emploi", "#jobs");
    return vacancyDetail(j, photo, link, user, { esc, btn, icon, chips, date });
  }
  return (
    back("Offres d’emploi", "#jobs") +
    header(
      `Offre n° ${id}`,
      j.title,
      j.company + " · " + j.city,
      btn("Candidatures", "#applications?job_id=" + j.id, "primary") +
        btn("Profils recommandés", "#rank/" + id) +
        (user.role !== "admin" ? btn("Modifier", "#editjob/" + id) : ""),
    ) +
    `<div class="two"><section class="panel"><h2>Missions</h2><p>${esc(j.description)}</p><h3>Compétences recherchées</h3>${chips(j.skills)}${j.preferred_skills?.length ? "<h3>Compétences souhaitées en complément</h3>" + chips(j.preferred_skills) : ""}</section><section class="panel"><h2>Conditions du poste</h2>${details(
      [
        ["Contrat", j.contract],
        ["Date limite", j.deadline ? date(j.deadline) : "Non précisée"],
        ["Ville", j.city],
        ["Statut", j.status],
        [
          "Expérience souhaitée",
          j.experience == null ? "À préciser" : j.experience + " mois",
        ],
        [
          "Formation",
          j.education == null ? "À préciser" : "Bac +" + j.education,
        ],
        ["Langues", j.languages.join(", ") || "À préciser"],
      ],
    )}</section></div>`
  );
}
async function ranking(page, id, q) {
  const forJob = page === "rank",
    o = await api(forJob ? "/jobs/" + id : "/candidates/" + id);
  const d = await api(
    (forJob
      ? "/jobs/" + id + "/candidates"
      : "/candidates/" + id + "/recommendations") +
      "?" +
      q,
  );
  if (!forJob && user.role === "candidate") {
    return (
      header(
        "Selon mon profil",
        "Offres recommandées",
        o.title || o.name,
        btn("Modifier mon profil", "#profile/" + id),
      ) +
      jobGrid(
        d.items,
        { esc, icon },
        {
          candidateId: id,
          source: "recommend",
          query: q.toString(),
          saved: await savedJobs(api),
        },
      ) +
      pages(page + "/" + id, q, d)
    );
  }
  const selected =
    forJob && user.role === "employer"
      ? await api("/jobs/" + id + "/shortlist")
      : null;
  const shortlist = selected?.length
    ? `<details class="selection"><summary>Présélection · ${selected.length}</summary>${selected.map((row) => btn(esc(row.name), "#match/" + row.id + "/" + id, "btn")).join(" ")}</details>`
    : "";
  const compareForm =
    forJob && d.items.length >= 2
      ? `<form id="compare" data-id="${id}" class="filters"><label>Premier profil<select name="first" aria-label="Premier profil">${d.items.map((r) => `<option value="${r.id}">${esc(r.label)}</option>`).join("")}</select></label><label>Second profil<select name="second" aria-label="Second profil">${d.items.map((r, i) => `<option value="${r.id}" ${i === 1 ? "selected" : ""}>${esc(r.label)}</option>`).join("")}</select></label><button class="btn">Comparer</button><div class="errors"></div></form>`
      : "";
  return (
    back(
      forJob ? "Fiche de l’offre" : "Profil candidat",
      "#" + (forJob ? "job" : "profile") + "/" + id,
    ) +
    header(
      "Rapprochement",
      forJob ? "Profils recommandés" : "Offres recommandées",
      forJob ? o.title : o.name,
    ) +
    `<section class="panel">${shortlist}${compareForm}${table(
      [
        forJob ? "Candidat" : "Poste",
        "Ville",
        "Compatibilité",
        "Poids documenté",
        "Analyse",
        ...(selected ? ["Présélection"] : []),
      ],
      d.items.map((r) => [
        forJob ? esc(r.label) : btn(esc(r.label), "#job/" + r.id, "textlink"),
        esc(r.city) || "—",
        r.score == null
          ? "À préciser"
          : `<span class="rank-score"><i style="--score:${Number(r.score)}%"></i>${r.score} %</span>`,
        r.coverage + " %",
        btn(
          "Examiner",
          "#match/" + (forJob ? r.id : id) + "/" + (forJob ? id : r.id),
          "textlink",
        ),
        ...(selected
          ? [
              `<button class="textlink" data-action="shortlist" data-id="${id}" data-person="${r.id}" data-selected="${selected.some((c) => c.id === r.id)}">${selected.some((c) => c.id === r.id) ? "Retirer" : "Présélectionner"}</button>`,
            ]
          : []),
      ]),
    )}${pages(page + "/" + id, q, d)}</section>`
  );
}
async function match(c, j, application) {
  const m = await api("/matching/compute", "POST", {
      candidate_id: Number(c),
      job_id: Number(j),
    }),
    a = application;
  return (
    (a
      ? back("Registre des candidatures", change("applications", route().query))
      : user.role === "candidate" && route().query.has("offer")
        ? back("Retour à l’offre", "#job/" + j)
        : back(
            "Recommandations",
            user.role === "candidate" ? "#recommend/" + c : "#rank/" + j,
          )) +
    header(
      a ? "Candidature n° " + a.id : "Examen du rapprochement",
      user.role === "candidate" ? m.title : m.name,
      user.role === "candidate"
        ? a?.company || "Offre recommandée"
        : m.title + (a ? " · " + a.company : ""),
      a ? badge(a.status) : "",
    ) +
    (a ? tracking(a, user, { esc, btn, icon, opt, statuses }) : "") +
    `<section class="score match-summary"><div><p class="overline">Compatibilité du profil</p><span class="display">${m.score == null ? "Non évalué" : m.score + " %"}</span></div><div><strong>${esc(m.summary)}</strong><p>${m.score == null ? "Le profil ne contient pas encore assez d’informations pour établir un score." : m.missing.length ? "À vérifier : " + esc(m.missing.slice(0, 3).join(", ")) + "." : "Toutes les compétences demandées figurent dans le profil."}</p><details><summary>Comment lire le score ?</summary><p>Les critères renseignés couvrent ${m.coverage} % de la pondération. Chaque critère évalué contribue selon son poids. Les critères inconnus sont exclus du calcul. Le score mesure la correspondance au poste et ne prédit pas l’embauche.</p></details></div></section><div class="two"><section class="panel"><h2>Analyse par critère</h2>${Object.entries(
      m.components,
    )
      .map(
        ([k, v]) =>
          `<div class="factor"><div><strong>${esc(k)}</strong>${user.role === "candidate" ? "" : `<small>Poids ${m.weights[k]} %</small>`}</div><div class="meter" aria-hidden="true">${v == null ? "" : `<i style="width:${v}%"></i>`}</div><b>${v == null ? "—" : Math.round(v) + " %"}</b></div>`,
      )
      .join(
        "",
      )}${user.role === "admin" ? `<p class="meta">Modèle ${esc(m.model)} · Pondération v${m.configuration}</p>` : ""}</section><section class="panel"><h2>Éléments du dossier</h2><h3>Compétences communes</h3>${m.present.length ? chips(m.present) : empty("Aucune correspondance déclarée.")}<h3>Compétences à vérifier</h3>${m.missing.length ? chips(m.missing) : empty("Toutes les compétences demandées sont renseignées.")}${details(
      [
        [
          "Expérience · profil / offre",
          m.experience.map((x) => (x == null ? "—" : x + " mois")).join(" / "),
        ],
        [
          "Formation · profil / offre",
          m.education.map((x) => (x == null ? "—" : "Bac +" + x)).join(" / "),
        ],
        ["Villes", m.cities.map((x) => x || "Non renseignée").join(" / ")],
        [
          "Langues · profil / offre",
          m.languages.map((x) => x.join(", ") || "—").join(" / "),
        ],
      ],
    )}</section></div>${["advisor", "employer"].includes(user.role) ? `<section class="panel" style="margin-top:18px"><h2>Avis interne</h2><form id="decision" data-id="${m.id}" class="filters"><label>Avis sur le rapprochement<select aria-label="Avis sur le rapprochement" name="decision">${opt(["À proposer", "À approfondir", "Écarté après examen"])}</select></label><button class="btn">Consigner l’avis</button></form></section>` : ""}`
  );
}
async function comparison(id, q) {
  const first = q.get("first"),
    second = q.get("second");
  const results = await api(
    `/jobs/${id}/comparison?first=${encodeURIComponent(first)}&second=${encodeURIComponent(second)}`,
  );
  const job = await api("/jobs/" + id),
    [a, b] = results;
  return (
    back("Profils recommandés", "#rank/" + id) +
    header("Comparaison des profils", job.title, job.company) +
    `<section class="panel">${table(
      ["Critère", esc(a.name), esc(b.name)],
      [
        [
          "Compatibilité",
          ...results.map((r) =>
            r.score == null ? "Non évaluée" : r.score + " %",
          ),
        ],
        ["Poids documenté", ...results.map((r) => r.coverage + " %")],
        [
          "Compétences communes",
          ...results.map((r) => esc(r.present.join(", ") || "Aucune")),
        ],
        [
          "Expérience",
          ...results.map((r) =>
            r.experience[0] == null
              ? "Non renseignée"
              : r.experience[0] + " mois",
          ),
        ],
        [
          "Formation",
          ...results.map((r) =>
            r.education[0] == null
              ? "Non renseignée"
              : "Bac +" + r.education[0],
          ),
        ],
        ["Ville", ...results.map((r) => esc(r.cities[0] || "À préciser"))],
        [
          "Langues",
          ...results.map((r) => esc(r.languages[0].join(", ") || "À préciser")),
        ],
        ...Object.keys(a.components).map((k) => [
          esc(k) + " · " + a.weights[k] + " %",
          ...results.map((r) =>
            r.components[k] == null
              ? "Non évalué"
              : Math.round(r.components[k]) + " %",
          ),
        ]),
        [
          "Compétences à vérifier",
          ...results.map((r) => esc(r.missing.join(", ") || "Aucune")),
        ],
      ],
    )}</section>`
  );
}
async function decisions() {
  const rows = await api("/decisions");
  return (
    header(
      "Suivi du rapprochement",
      "Avis consignés",
      "Les avis les plus récents figurent en tête de liste.",
    ) +
    `<section class="panel">${
      rows.length
        ? table(
            ["Candidat", "Poste", "Score à l’examen", "Avis", "Date"],
            rows.map((r) => [
              esc(r.name),
              esc(r.title),
              r.score == null ? "—" : r.score + " %",
              esc(r.decision),
              date(r.created),
            ]),
          )
        : empty(
            "Aucun avis consigné. Examinez un rapprochement pour enregistrer votre avis.",
          )
    }</section>`
  );
}
async function operations() {
  const d = await api("/admin/operations");
  return (
    header("Administration", "Exploitation", "Moteur actif · " + d.model) +
    `<section class="panel"><h2>Traitements récents</h2>${
      d.runs.length
        ? table(
            [
              "Exécution (UTC)",
              "État",
              "Dossiers examinés",
              "Incomplets",
              "Vecteurs actualisés",
              "Durée",
            ],
            d.runs.map((r) => [
              date(r.started) + " · " + esc(r.started.slice(11, 16)),
              esc(r.state),
              r.report?.examines ?? "—",
              r.report?.profils_ou_offres_incomplets ?? "—",
              r.report?.vecteurs_actualises ?? "—",
              r.finished
                ? (
                    (Date.parse(r.finished + "Z") -
                      Date.parse(r.started + "Z")) /
                    1000
                  ).toLocaleString("fr-FR", { maximumFractionDigits: 2 }) + " s"
                : "En cours",
            ]),
          )
        : empty("Aucun traitement enregistré.")
    }</section><section class="panel" style="margin-top:18px"><h2>Comptes locaux</h2>${table(
      ["Utilisateur", "Espace"],
      d.users.map((u) => [esc(u.name), esc(roleNames[u.role])]),
    )}</section>`
  );
}

async function render() {
  if (!user) return loginView();
  document.querySelector("#main")?.setAttribute("inert", "");
  const seq = ++revision,
    {
      parts: [page, id, j],
      query,
    } = route();
  const loading = setTimeout(() => {
    if (seq === revision && user)
      frame(
        '<section class="panel" aria-busy="true"><p role="status">Chargement du dossier…</p><div class="skeleton"></div></section>',
        page,
      );
  }, 450);
  let content;
  try {
    switch (page) {
      case "compare":
        content = await comparison(id, query);
        break;
      case "decisions":
        content = await decisions();
        break;
      case "accounts": {
        const [users, companies] = await Promise.all([
          api("/admin/users"),
          api("/companies"),
        ]);
        content = accountsView(users, companies, {
          header,
          input,
          esc,
          table,
          roleNames,
        });
        break;
      }
      case "evaluation":
        content = await evaluation({ header, table, api, esc });
        break;
      case "operations":
        content = await operations();
        break;
      case "home":
        content = await home();
        break;
      case "jobs":
      case "applications":
      case "candidates":
      case "saved":
        content = await registry(page, query);
        break;
      case "profile":
        content = await profile(id);
        break;
      case "job":
        content = await job(id);
        break;
      case "editjob":
      case "newjob": {
        const edit = page === "editjob";
        const obj = edit ? await api("/jobs/" + id) : {};
        content =
          back("Offres d’emploi", "#jobs") +
          header(
            "Recrutement",
            edit ? "Modifier l’offre" : "Publier une offre",
          ) +
          editForm(obj, true);
        break;
      }
      case "rank":
      case "recommend":
        content = await ranking(page, id, query);
        break;
      case "match":
        content = await match(id, j);
        break;
      case "application": {
        const a = await api("/applications/" + id);
        content = await match(a.candidate_id, a.job_id, a);
        break;
      }
      case "company":
        content = companySection(
          await api("/companies/" + id),
          user.role === "employer",
          { esc, input, header, details, back },
        );
        break;
      case "companies": {
        const list = await api("/companies");
        content =
          header(
            "Répertoire",
            user.role === "employer" ? "Mon entreprise" : "Employeurs",
          ) +
          `<section class="panel">${table(
            ["Raison sociale", "Offres enregistrées"],
            list.map((r) => [
              btn(esc(r.name), "#company/" + r.id, "textlink"),
              r.jobs,
            ]),
          )}</section>`;
        break;
      }
      case "audit": {
        const list = await api("/audit");
        content =
          header("Traçabilité", "Journal d’activité") +
          `<section class="panel">${table(
            ["Date", "Heure (UTC)", "Opération"],
            list.map((r) => [
              date(r.created),
              esc(r.created.slice(11, 16)),
              esc(r.action),
            ]),
          )}</section>`;
        break;
      }
      case "config": {
        const cfg = await api("/admin/config");
        content =
          header(
            "Administration",
            "Pondération du rapprochement",
            "Configuration active · Version " + cfg.id,
          ) +
          `<form id="config" class="panel"><div class="splitform">${Object.entries(
            cfg.weights,
          )
            .map(([k, v]) =>
              input(k + " (%)", k, v, "number", 'min="0" max="100" required'),
            )
            .join(
              "",
            )}</div><div class="errors"></div><div class="formfoot"><span><output id="total"></output></span><button class="primary">Appliquer la pondération</button></div></form>`;
        break;
      }
      default:
        content =
          header("Navigation", "Page introuvable") +
          btn("Revenir au bureau", "#home");
    }
  } catch (e) {
    content =
      header("Espace de travail", "Dossier indisponible") +
      `<p class="error">${esc(e.message)}</p>` +
      btn("Revenir au bureau", "#home");
  }
  clearTimeout(loading);
  if (seq === revision && user) {
    frame(content, page);
    formSections(document.querySelector("#offer, #profile"));
    updateWeights();
    currentHash = location.hash;
    dirty = false;
    window.scrollTo(0, 0);
  }
}
function confirmAction(title, body, label) {
  return new Promise((resolve) => {
    dialog.innerHTML = `<form method="dialog"><h2>${esc(title)}</h2><p>${esc(body)}</p><div class="actions"><button class="btn" value="cancel">Annuler</button><button class="primary" value="ok">${esc(label)}</button></div></form>`;
    dialog.returnValue = "cancel";
    dialog.addEventListener(
      "close",
      () => resolve(dialog.returnValue === "ok"),
      { once: true },
    );
    dialog.showModal();
  });
}
app.addEventListener("click", async (e) => {
  const el = e.target.closest("button,[data-action]");
  if (!el) {
    const active = e.target.closest(".rail.open a.active");
    if (active && active.hash === location.hash)
      document.querySelector(".shade")?.click();
    return;
  }
  if (el.dataset.role) {
    demoRole = el.dataset.role;
    loginView();
    return;
  }
  const action = el.dataset.action,
    id = el.dataset.id;
  try {
    if (action === "password") {
      const pass = document.querySelector("#pass");
      pass.type = pass.type === "password" ? "text" : "password";
      el.textContent = pass.type === "password" ? "Afficher" : "Masquer";
    }
    if (action === "register") {
      register = !register;
      loginView();
    }
    if (action === "logout") {
      if (
        dirty &&
        !(await confirmAction(
          "Quitter sans enregistrer ?",
          "Vos modifications seront perdues.",
          "Quitter",
        ))
      )
        return;
      dirty = false;
      await api("/auth/logout", "POST");
      user = null;
      location.hash = "";
      loginView();
    }
    if (action === "menu") {
      const rail = document.querySelector(".rail");
      const open = rail.classList.toggle("open");
      el.closest(".shell")
        .querySelector(".menu")
        .setAttribute("aria-expanded", String(open));
      let shade = document.querySelector(".shade");
      if (shade) shade.remove();
      else
        rail.insertAdjacentHTML(
          "afterend",
          '<button class="shade" data-action="menu" aria-label="Fermer la navigation"></button>',
        );
    }
    if (action === "shortlist") {
      const selected = el.dataset.selected === "true";
      await api(
        "/jobs/" + id + "/shortlist/" + el.dataset.person,
        selected ? "DELETE" : "PUT",
      );
      notify(
        selected
          ? "Profil retiré de la présélection."
          : "Profil présélectionné.",
      );
      await render();
    }
    if (action === "save") {
      if (el.disabled) return;
      el.disabled = true;
      let r;
      try {
        r = await api("/jobs/" + id + "/save", "POST");
      } finally {
        el.disabled = false;
      }
      notify(r.saved ? "Offre sauvegardée." : "Offre retirée des favoris.");
      if (
        !r.saved &&
        route().parts[0] === "saved" &&
        document.querySelectorAll(".vacancy").length === 1 &&
        route().query.has("offset")
      ) {
        const params = route().query;
        params.set(
          "offset",
          String(Math.max(0, Number(params.get("offset")) - 25)),
        );
        location.hash = change("saved", params);
        return;
      }
      if (el.classList.contains("bookmark") && route().parts[0] !== "saved") {
        el.setAttribute("aria-pressed", String(r.saved));
        el.setAttribute(
          "aria-label",
          (r.saved ? "Retirer des favoris" : "Sauvegarder") +
            " · " +
            el.closest("article").querySelector("h3").textContent,
        );
      } else await render();
    }
    if (
      action === "apply" &&
      (await confirmAction(
        "Transmettre la candidature ?",
        "Le recruteur pourra consulter votre parcours, votre formation et vos compétences. Vous pourrez suivre sa réponse dans Candidatures.",
        "Transmettre",
      ))
    ) {
      const a = await api("/jobs/" + id + "/apply", "POST");
      location.hash = "application/" + a.id;
      notify("Candidature transmise.");
    }
  } catch (err) {
    notify(err.message);
  }
});
app.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target,
    fd = new FormData(f),
    d = Object.fromEntries(fd),
    id = f.dataset.id,
    b = e.submitter || f.querySelector("button:not([type=button])");
  if (b) b.disabled = true;
  try {
    switch (f.id) {
      case "compare":
        if (d.first === d.second)
          throw Error("Sélectionnez deux profils distincts.");
        location.hash = "compare/" + id + "?" + new URLSearchParams(d);
        break;
      case "account":
      case "assignment": {
        d.company_id = d.company_id ? Number(d.company_id) : null;
        const target = d.user_id;
        delete d.user_id;
        if (
          f.id === "assignment" &&
          !(await confirmAction(
            "Modifier l’affectation ?",
            "Les sessions actives de ce compte seront fermées.",
            "Confirmer",
          ))
        )
          break;
        await api(
          f.id === "account"
            ? "/admin/users"
            : "/admin/users/" + target + "/role",
          f.id === "account" ? "POST" : "PATCH",
          d,
        );
        notify("Accès enregistré.");
        await render();
        break;
      }
      case "career":
        d.ended = d.ended || null;
        await api("/candidates/" + id + "/career", "POST", d);
        notify("Parcours mis à jour.");
        await render();
        break;
      case "company":
        await api("/companies/" + id, "PUT", d);
        notify("Fiche employeur enregistrée.");
        await render();
        break;
      case "login":
        user = await api(
          "/auth/" + (register ? "register" : "login"),
          "POST",
          d,
        );
        register = false;
        if (location.hash !== "#home") location.hash = "home";
        else await render();
        break;
      case "filters": {
        const p = new URLSearchParams();
        for (const [k, v] of fd) if (v.trim()) p.set(k, v.trim());
        location.hash = change(route().parts[0], p);
        break;
      }
      case "profile":
      case "offer": {
        for (const k of ["skills", "languages"])
          d[k] = d[k]
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean);
        for (const k of ["experience", "education"])
          d[k] = d[k] === "" ? null : Number(d[k]);
        const isJob = f.id === "offer";
        if (isJob) {
          d.preferred_skills = (d.preferred_skills || "")
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean);
          d.deadline = d.deadline || null;
        }
        const item = await api(
          isJob ? (id ? "/jobs/" + id : "/jobs") : "/candidates/" + id,
          id ? "PUT" : "POST",
          d,
        );
        notify(isJob ? "Offre enregistrée." : "Profil mis à jour.");
        dirty = false;
        if (isJob) location.hash = "job/" + item.id;
        else await render();
        break;
      }
      case "cv": {
        const r = await api("/cv/extract", "POST", fd);
        const target = document.querySelector("#profile [name=description]");
        if (
          target.value.trim() &&
          !(await confirmAction(
            "Remplacer le parcours ?",
            "Le texte du CV remplacera le contenu actuel du champ.",
            "Remplacer",
          ))
        )
          break;
        target.value = r.text;
        dirty = true;
        target.focus();
        notify("Texte importé. Relisez le parcours avant de l’enregistrer.");
        break;
      }
      case "stage":
        if (
          await confirmAction(
            "Modifier le statut ?",
            stageConfirmation(d, f.dataset.scheduled === "true"),
            "Confirmer",
          )
        ) {
          await api("/applications/" + id, "PATCH", d);
          notify("Suivi mis à jour.");
          await render();
        }
        break;
      case "decision":
        await api("/matching/" + id + "/feedback", "POST", d);
        notify("Avis consigné dans le journal.");
        break;
      case "config":
        if (
          !(await confirmAction(
            "Appliquer cette pondération ?",
            "Les nouveaux calculs utiliseront cette version. Les analyses archivées conservent leurs valeurs.",
            "Confirmer",
          ))
        )
          break;
        await api("/admin/config", "POST", {
          weights: Object.fromEntries(
            Object.entries(d).map(([k, v]) => [k, Number(v)]),
          ),
        });
        notify("Nouvelle pondération enregistrée.");
        await render();
        break;
    }
  } catch (err) {
    const box = f.querySelector(".errors");
    if (box) box.innerHTML = `<p class="error">${esc(err.message)}</p>`;
    else notify(err.message);
  } finally {
    if (b) b.disabled = false;
  }
});
function updateWeights() {
  const form = document.querySelector("#config");
  if (!form) return;
  const values = [...form.querySelectorAll("input")];
  const sum = values.reduce((n, x) => n + Number(x.value), 0);
  form.querySelector("#total").textContent = "Total : " + sum + " % sur 100 %";
  form.querySelector("button").disabled = sum !== 100 || !form.checkValidity();
  values.forEach((x) => x.style.setProperty("--weight", Number(x.value) + "%"));
}
app.addEventListener("change", (e) => {
  if (e.target.matches("#stage select")) {
    const slot = e.target.form.querySelector(".slot");
    slot.disabled = slot.hidden = e.target.value !== "Entretien prévu";
  }
});
app.addEventListener("input", (e) => {
  if (e.target.closest("#config,#profile,#offer,#company,#career,#stage"))
    dirty = true;
  if (e.target.closest("#config")) updateWeights();
});
window.addEventListener("beforeunload", (e) => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = true;
  }
});
window.addEventListener("hashchange", async () => {
  if (dirty && user) {
    const next = location.hash;
    history.replaceState(null, "", currentHash || "#home");
    if (
      !(await confirmAction(
        "Quitter sans enregistrer ?",
        "Les modifications en cours seront perdues.",
        "Quitter",
      ))
    )
      return;
    history.replaceState(null, "", next || "#home");
    dirty = false;
  }
  await render();
});
window.addEventListener("keydown", (e) => {
  if (e.key === "Escape") document.querySelector(".shade")?.click();
});
try {
  user = await api("/auth/me");
} catch {}
await render();
