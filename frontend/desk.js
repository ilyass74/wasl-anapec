export function signIn(register, selected, { brand, roleNames, icon }) {
  const roles = Object.entries(roleNames)
    .map(
      ([key, name]) =>
        `<button type="button" data-role="${key}" aria-pressed="${selected === key}">${name}</button>`,
    )
    .join("");
  return `<div class="access">
 <div class="portrait" role="img" aria-label="Entretien avec une conseillère en emploi"></div>
 <main id="main" class="access-main">
 <div class="access-inner">${brand}
 <h1>${register ? "Inscription candidat" : "Connexion"}</h1>
 <p class="muted">${register ? "Créez votre dossier pour postuler et suivre vos démarches." : "Retrouvez vos offres et le suivi de vos candidatures."}</p>
 <form id="login">
 ${register ? '<label>Nom complet<input name="name" autocomplete="name" minlength="2" required></label>' : ""}
 <label>Adresse électronique<input type="email" name="email" autocomplete="username" placeholder="nom@exemple.ma" value="${register ? "" : selected + "@demo.local"}" required></label>
 <label for="pass">Mot de passe</label><div class="passbox"><input id="pass" name="password" type="password" autocomplete="${register ? "new-password" : "current-password"}" minlength="${register ? 10 : 1}" value="${register || !["localhost", "127.0.0.1"].includes(location.hostname) ? "" : "Atelier-Driss-26"}" required><button type="button" data-action="password">Afficher</button></div>
 ${register ? '<p class="meta">10 caractères minimum.</p>' : ""}<div class="errors" role="alert"></div>
 <button class="primary" type="submit">${register ? "Créer mon compte" : "Accéder à mon espace"} ${icon("arrow")}</button></form>
 <button class="textlink" data-action="register">${register ? "Revenir à la connexion" : "Créer un compte candidat"}</button>
 ${register ? "" : `<div class="trial"><h2>Comptes de démonstration</h2><div>${roles}</div></div>`}
 <footer>Environnement de démonstration · Données fictives</footer></div></main></div>`;
}

export async function advisorDesk(d, tab, ui) {
  const {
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
  } = ui;
  const status =
    tab === "pending"
      ? "À examiner"
      : tab === "interviews"
        ? "Entretien prévu"
        : "";
  const url = status ? "?status=" + encodeURIComponent(status) : "";
  const rows = status
    ? (await api("/applications" + url + "&limit=7")).items
    : d.recent;
  const count = (s) => d.statuses[s] || 0;
  const stats = [
    ["À examiner", count("À examiner"), "#home?tab=pending", "files"],
    [
      "Entretiens prévus",
      count("Entretien prévu"),
      "#home?tab=interviews",
      "people",
    ],
    ["Offres ouvertes", d.jobs, "#jobs?status=Ouverte", "jobs"],
  ];
  const tabs = [
    ["recent", "Activité récente"],
    ["pending", "À examiner"],
    ["interviews", "Entretiens"],
  ];
  return (
    header("Vue d’ensemble", "Bureau du conseiller", "", exportBtn) +
    `<section class="summaryline">${stats.map(([label, n, href, key]) => `<a href="${href}"><span class="stat-icon">${icon(key)}</span><div><small>${label}</small><strong>${n}</strong></div>${icon("arrow")}</a>`).join("")}</section>
 ${ui.agenda}<div class="desk-grid"><section class="panel inbox">
 <div class="sectitle"><h2>Suivi des candidatures</h2>${btn("Tout voir", "#applications" + url, "linkbtn")}</div>
 <nav class="switcher" aria-label="File de travail">${tabs.map(([key, label]) => `<a href="#home?tab=${key}" ${key === tab ? 'aria-current="page"' : ""}>${label}</a>`).join("")}</nav>
 ${rows.map((r) => `<a class="listrow inbox-row" href="#application/${r.id}${url}"><span class="initial">${initial(r.name)}</span><div class="grow"><strong>${esc(r.name)}</strong><span class="meta">${esc(r.title)}</span></div><div class="place">${esc(r.city)}<span class="meta">${date(r.updated)}</span></div>${badge(r.status)}${icon("arrow")}</a>`).join("") || '<p class="empty">Aucun dossier dans cette sélection.</p>'}</section>
 <aside class="side-stack"><section class="panel"><h2>Répartition par statut</h2><p class="meta">${d.total} candidatures</p>${statuses.map((st, i) => `<a class="dist" href="#applications?status=${encodeURIComponent(st)}"><span>${st}</span><b>${count(st)}</b><div class="track"><i class="segment-${i}" style="width:${(100 * count(st)) / (d.total || 1)}%"></i></div></a>`).join("")}</section>
 <section class="panel shortcuts"><h2>Accès rapides</h2>${[
   ["candidates", "Rechercher un candidat"],
   ["jobs", "Consulter les offres"],
   ["decisions", "Relire mes avis"],
 ]
   .map(([url, label]) => btn(label + icon("arrow"), "#" + url, "linkbtn"))
   .join("")}</section></aside></div>`
  );
}
export async function evaluation({ header, table, api, esc }) {
  const [lex, mini, load, health] = await Promise.all([
    ..."evaluation-lexicale evaluation-minilm tp4"
      .split(" ")
      .map(async (file) => {
        const response = await fetch(`/assets/${file}.json`);
        if (!response.ok) throw Error("Mesures locales indisponibles.");
        return response.json();
      }),
    api("/health"),
  ]);
  const rows = [
    ["Mots-clés", lex.resultats.mots_cles],
    ["TF-IDF", lex.resultats.tfidf],
    ["Hybride lexical", lex.resultats.hybride],
    ["MiniLM seul", mini.resultats.semantique],
    ["Hybride MiniLM", mini.resultats.hybride],
  ];
  const format = (x) =>
    Number(x).toLocaleString("fr-MA", { maximumFractionDigits: 4 });
  return (
    header(
      "Administration",
      "Évaluation des modèles",
      "Moteur actif · " + health.model,
    ) +
    `<section class="panel"><h2>Qualité du classement</h2><p class="muted">Essai synthétique du 18 décembre 2026 · ${mini.requetes} requêtes et ${mini.offres} offres · un résultat pertinent par requête</p>
 ${table(
   [
     "Méthode",
     "Précision à 3",
     "Rappel à 3",
     "NDCG à 3",
     "MRR",
     "Médiane (ms)",
     "Paires/s",
   ],
   rows.map(([name, m]) => [
     name,
     ...[
       "precision@3",
       "rappel@3",
       "ndcg@3",
       "mrr",
       "latence_mediane_ms",
       "paires_par_seconde",
     ].map((k) => format(m[k])),
   ]),
 )}
 <details class="following"><summary>Interpréter ces résultats</summary><p>Le NDCG à 3 valorise les réponses pertinentes en tête de liste. Le MRR mesure le rang réciproque moyen de la première réponse pertinente. Avec une seule offre pertinente, la précision à trois atteint au maximum un tiers. Ces essais dépendent du cache et du jeu synthétique.</p></details></section>
 <div class="two following"><section class="panel"><h2>Temps de réponse</h2><p class="meta">Mesures archivées · 4 utilisateurs, 5 passages</p>${table(
   ["Route", "Requêtes", "Erreurs", "P95"],
   Object.entries(load).map(([name, v]) => [
     esc(name),
     v.samples,
     v.errors,
     v.p95_ms + " ms",
   ]),
 )}<p class="meta">Le calcul des recommandations est évalué séparément.</p></section>
 <section class="panel"><h2>Suivi du service</h2><p>Ces mesures sont issues du dernier essai enregistré. Elles ne décrivent pas la charge actuelle.</p><p>Consultez le journal des traitements pour vérifier leur état et identifier les dossiers incomplets.</p><a class="btn following" href="#operations">Consulter les traitements</a></section></div>`
  );
}
export function formSections(form) {
  if (!form) return;
  const fields = form.querySelector(".splitform");
  const groups =
    form.id === "offer"
      ? [
          ["Poste et missions", ["title", "city", "description"]],
          [
            "Profil recherché",
            [
              "education",
              "experience",
              "skills",
              "preferred_skills",
              "languages",
            ],
          ],
          ["Contrat et publication", ["contract", "deadline", "status"]],
        ]
      : [
          ["Projet professionnel", ["title", "city"]],
          [
            "Parcours et compétences",
            ["experience", "education", "skills", "languages", "description"],
          ],
        ];
  for (const [title, names] of groups) {
    const section = document.createElement("fieldset");
    section.innerHTML = `<legend>${title}</legend><div class="splitform"></div>`;
    for (const name of names) {
      const field = fields.querySelector(`[name="${name}"]`);
      if (field) section.lastElementChild.append(field.closest("label"));
    }
    fields.before(section);
  }
  if (!fields.children.length) fields.remove();
}
