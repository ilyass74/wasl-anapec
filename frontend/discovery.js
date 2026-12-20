const sectors = [
  [/agricole|agronom|agriculture/i, 15],
  [/data|dévelop|logiciel|informatique|machine learning|numérique/i, 0],
  [/maintenance|industrie|mécani|production|électri/i, 1],
  [/hôtel|réceptionniste|tourisme|restauration/i, 2],
  [/laboratoire|pharmac|santé|médic|infirm/i, 3],
  [/compta|financ|gestionnaire de paie|ressources humaines|administrati/i, 4],
  [/logistique|stock|supply|entrepôt|transport/i, 5],
  [/clientèle|appel|téléconseil|support/i, 6],
  [/chantier|bâtiment|travaux|génie civil/i, 7],
  [/vente|magasin|commercial|boutique/i, 8],
];

// Positions dans les deux planches de photographies, par famille de métiers.
const variations = new Map([
  [0, [0, 16]],
  [1, [1, 17]],
  [4, [9, 4, 10, 11]],
  [5, [5, 12, 13, 14]],
]);
function illustration(title, id, used) {
  const sector = sectors.find(([pattern]) => pattern.test(title))?.[1];
  const choices = variations.get(sector) ?? [sector];
  const start = id % choices.length;
  for (let i = 0; i < choices.length; i++) {
    const index = choices[(start + i) % choices.length];
    if (!used.has(index)) return index;
  }
  return choices[start];
}

export function jobPhoto(title, id, selected) {
  const sector = sectors.find(([pattern]) => pattern.test(title))?.[1];
  const index =
    selected !== null &&
    (variations.get(sector) ?? [sector]).includes(Number(selected))
      ? Number(selected)
      : illustration(title, id, new Set());
  if (index == null)
    return '<span class="job-photo abstract" aria-hidden="true"></span>';
  const row = Math.floor((index % 9) / 3);
  return `<span class="job-photo ${index >= 9 ? "alternate" : ""}" style="--col:${(index % 3) * 50}%;--row:${row * 50}%" aria-hidden="true"></span>`;
}

export function jobGrid(
  rows,
  { esc, icon },
  { candidateId, saved, source = "jobs", query = "" } = {},
) {
  if (!rows.length)
    return `<p class="empty">${source === "saved" && !query ? "Vous n’avez pas encore sauvegardé d’offre." : source === "recommend" ? "Aucune recommandation disponible pour le moment." : "Aucune offre ne correspond à votre recherche."} <a class="textlink" href="#jobs">Voir les offres</a></p>`;
  const recent = [];
  return `<div class="vacancies">${rows
    .map((r) => {
      const title = r.title ?? r.label;
      const favorited = saved?.has(r.id);
      const params = new URLSearchParams(query);
      params.set("from", source);
      const image = illustration(title, r.id, new Set(recent.slice(-3)));
      recent.push(image);
      if (image !== undefined) params.set("photo", image);
      const save = saved
        ? `<button class="bookmark" data-action="save" data-id="${r.id}" aria-pressed="${favorited}" aria-label="${favorited ? "Retirer des favoris" : "Sauvegarder"} · ${esc(title)}">${icon("save")}</button>`
        : "";
      const score = r.score == null ? "À préciser" : r.score + " %";
      const analysis = candidateId
        ? `<a class="insight" href="#match/${candidateId}/${r.id}">Compatibilité · ${score} ${icon("arrow")}</a>`
        : "";
      return `<article class="vacancy"><div class="cover">${jobPhoto(title, r.id, image)}${save}</div>
    <div class="job-meta">${esc(r.city || "Ville non précisée")}${r.contract ? `<span>${esc(r.contract)}</span>` : ""}<small>Réf. ${r.id}</small></div>
    <h3><a href="#job/${r.id}?${esc(params.toString())}">${esc(title)}</a></h3>
    ${r.company ? `<p>${esc(r.company)}</p>` : ""}
    ${analysis}</article>`;
    })
    .join("")}</div>`;
}

export async function savedJobs(api) {
  const ids = new Set();
  let offset = 0;
  while (true) {
    const page = await api(`/jobs?saved=true&limit=100&offset=${offset}`);
    page.items.forEach((row) => ids.add(row.id));
    offset += page.items.length;
    if (!page.items.length || offset >= page.total) return ids;
  }
}

export function applicationTabs(query, statuses, overview) {
  const current = query.get("status") || "";
  const items = ["", ...statuses].map((status) => {
    const params = new URLSearchParams(query);
    params.delete("offset");
    if (status) params.set("status", status);
    else params.delete("status");
    const number = overview
      ? status
        ? overview.statuses[status] || 0
        : overview.total
      : null;
    return `<a href="#applications${params.size ? "?" + params : ""}" ${current === status ? 'aria-current="page"' : ""}>${status || "Toutes"}${number === null ? "" : `<span>${number}</span>`}</a>`;
  });
  return `<nav class="stage-tabs" aria-label="Filtrer par statut">${items.join("")}</nav>`;
}
