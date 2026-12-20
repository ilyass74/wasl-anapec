export function accountsView(users, companies, ui) {
  const { header, input, esc, table, roleNames } = ui;
  const roles = Object.entries(roleNames)
    .map(([key, value]) => `<option value="${key}">${esc(value)}</option>`)
    .join("");
  const companiesList =
    '<option value="">Sans rattachement</option>' +
    companies
      .map((c) => `<option value="${c.id}">${esc(c.name)}</option>`)
      .join("");
  const assignment = `<label>Espace<select name="role" aria-label="Espace">${roles}</select></label><label>Entreprise pour un accès recruteur<select name="company_id" aria-label="Entreprise">${companiesList}</select></label>`;
  return (
    header("Administration", "Gestion des accès") +
    `<section class="panel">${table(
      ["Utilisateur", "Espace", "Entreprise"],
      users.map((u) => [
        esc(u.name),
        esc(roleNames[u.role]),
        esc(companies.find((c) => c.id === u.company_id)?.name || "—"),
      ]),
    )}</section>
  <div class="two following"><form class="panel" id="account"><h2>Créer un accès</h2>${input("Nom complet", "name", "", "text", 'required minlength="2"')}${input("Adresse électronique", "email", "", "email", "required")}${input("Mot de passe initial", "password", "", "password", 'required minlength="10" autocomplete="new-password"')}${assignment}<div class="errors"></div><div class="formfoot"><button class="primary">Créer l’accès</button></div></form>
  <form class="panel" id="assignment"><h2>Modifier une affectation</h2><label>Compte<select name="user_id" aria-label="Compte">${users.map((u) => `<option value="${u.id}">${esc(u.name)} · ${esc(roleNames[u.role])}</option>`).join("")}</select></label>${assignment}<p class="formnote">La modification ferme les sessions de ce compte.</p><div class="errors"></div><button class="btn">Modifier l’affectation</button></form></div>`
  );
}
