/* =====================================================================
   VeriTwin — interface
   L'analyse est présentée comme un parcours guidé en six écrans.
   Les résultats arrivent du serveur en direct (Server-Sent Events) ;
   chaque écran se remplit dès que son étape est terminée.
   ===================================================================== */
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const plural = (n, s, p) => `${n} ${n > 1 ? p : s}`;
const sec = (d) => `${String(d).replace(".", ",")} s`;

const ICON_OK = '<svg viewBox="0 0 10 10"><path d="M2 5.2l2 2 4-4.4"/></svg>';
const ICON_KO = '<svg viewBox="0 0 10 10"><path d="M3 3l4 4M7 3l-4 4"/></svg>';
const ARROW = '<svg viewBox="0 0 14 14"><path d="M2 7h10M8 3l4 4-4 4"/></svg>';

const ROLES = { testeur: "Testeur", jumeau: "Jumeau", arbitre: "Arbitre", docteur: "Docteur" };
const GRAVITE = { critique: "ko", majeure: "warn", mineure: "" };
const COURT = { partitions: "Partitions", limites: "Limites", decision: "Décision", erreur: "Erreur", hasard: "Hasard" };
const COUPABLE = { programme: "Programme en cause", jumeau: "Jumeau en cause", specification: "Spécification ambiguë" };
const TITRES = ["", "Préparer les tests", "Écrire le jumeau", "Comparer", "Juger", "Réparer", "Résultat"];
const ETAPE_ECRAN = { testeur: 1, jumeau: 2, execution: 3, arbitre: 4, docteur: 5, synthese: 6 };

const state = {
  config: null, exemples: [], choix: null, techniques: [], journal: [], source: "", cas: new Map(),
  verdict: null, correction: null, resume: null, analyse: null, running: false,
  ecran: 1, pret: new Set(), vus: 0, nbDesacc: 0, exemplesDesacc: [], tousDesacc: [], ecranFinal: null,
};

const entreesTexte = (e) => Object.entries(e).map(([k, v]) =>
  `${k}=${typeof v === "string" ? JSON.stringify(v) : v === null ? "None" : v === true ? "True" : v === false ? "False" : v}`).join(", ");

/* ---------------------------------------------------------------- Navigation entre pages */
function showPage(id) {
  $$(".page").forEach((p) => p.classList.toggle("active", p.id === `page-${id}`));
  $$(".nav-item").forEach((a) => a.classList.toggle("active", a.dataset.page === id));
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", () => showPage(location.hash.slice(1) || "web"));

/* ---------------------------------------------------------------- Code coloré */
const KW = /\b(def|return|if|elif|else|for|in|while|import|from|as|raise|not|and|or|True|False|None|try|except|with|lambda|class|pass|break|continue|is)\b/;
const TOKEN = /("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|#[^\n]*|\b(?:def|return|if|elif|else|for|in|while|import|from|as|raise|not|and|or|True|False|None|try|except|with|lambda|class|pass|break|continue|is)\b|\b\d+(?:\.\d+)?\b)/g;

function highlight(code) {
  let out = "", last = 0;
  code.replace(TOKEN, (m, _g, idx) => {
    out += esc(code.slice(last, idx));
    const cls = m[0] === "#" ? "tk-com" : (m[0] === '"' || m[0] === "'") ? "tk-str" : /\d/.test(m[0]) ? "tk-num" : KW.test(m) ? "tk-kw" : "";
    out += m.split("\n").map((p) => `<span class="${cls}">${esc(p)}</span>`).join("\n");
    last = idx + m.length;
    return m;
  });
  return out + esc(code.slice(last));
}

function renderCode(el, code) {
  const lignes = highlight(code.replace(/\s+$/, "")).split("\n");
  el.innerHTML = `<table>${lignes.map((l, i) => `<tr><td class="ln">${i + 1}</td><td class="src">${l || " "}</td></tr>`).join("")}</table>`;
}

function renderDiff(el, diff) {
  el.innerHTML = `<table>${diff.map((d) => {
    const signe = d.t === "ajout" ? "+" : d.t === "retrait" ? "−" : "";
    const texte = d.t === "info" ? esc(d.texte) : highlight(d.texte.slice(1));
    return `<tr class="${d.t}"><td class="sign">${signe}</td><td class="src">${texte || " "}</td></tr>`;
  }).join("")}</table>`;
}

function markdown(md) {
  const inline = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>");
  let html = "", liste = false;
  for (const ligne of md.split("\n")) {
    const l = ligne.trim();
    if (l.startsWith("- ")) { if (!liste) { html += "<ul>"; liste = true; } html += `<li>${inline(l.slice(2))}</li>`; continue; }
    if (liste) { html += "</ul>"; liste = false; }
    if (l.startsWith("## ")) html += `<h2>${inline(l.slice(3))}</h2>`;
    else if (l.startsWith("# ")) html += `<h1>${inline(l.slice(2))}</h1>`;
    else if (l) html += `<p>${inline(l)}</p>`;
  }
  return html + (liste ? "</ul>" : "");
}

function afficherErreur(sel, msg) {
  const a = $(sel); a.hidden = false; a.textContent = msg;
}

/* ---------------------------------------------------------------- Configuration et accueil */
async function chargerConfig() {
  const c = await (await fetch("/api/config")).json();
  state.config = c;
  state.exemples = c.exemples;

  renderRoles(c.roles);

  const ex = c.exemples.map((e) => `<option value="${esc(e.id)}">${esc(e.nom)}</option>`).join("");
  $("#banc-exemple").innerHTML = ex;
  $("#spec-exemple").innerHTML = ex;
  renderCartesProgrammes();
  choisirProgramme(c.exemples[0].id);
  majSpec();
}

function renderRoles(roles) {
  $("#tbl-roles").innerHTML = `<tr><th>Rôle</th><th>Fournisseur et modèle</th><th>Tâche</th></tr>` +
    Object.entries(roles || {}).map(([r, d]) => `<tr><td><b>${ROLES[r] || esc(r)}</b></td><td class="mono">${esc(d)}</td><td class="muted">${{
      testeur: "Concevoir les cas de test et relever les ambiguïtés",
      jumeau: "Réécrire le programme depuis la spécification",
      arbitre: "Décider qui a tort à chaque désaccord",
      docteur: "Diagnostiquer et corriger le défaut",
    }[r] || ""}</td></tr>`).join("");
}

function renderCartesProgrammes() {
  $("#prog-cards").innerHTML = state.exemples.map((e) => {
    return `<button class="prog-card" data-id="${esc(e.id)}"><span class="pc-nom">${esc(e.nom)}</span>
      <span class="pc-dom">${esc(e.domaine)}</span></button>`;
  }).join("") + `<button class="prog-card perso" data-id="perso"><span class="pc-nom">Mon propre code</span>
      <span class="pc-dom">N'importe quelle fonction Python</span></button>`;
  $$("#prog-cards .prog-card").forEach((b) => b.addEventListener("click", () => choisirProgramme(b.dataset.id)));
}

function exempleChoisi() {
  return state.exemples.find((e) => e.id === state.choix);
}

function choisirProgramme(id) {
  state.choix = id;
  $$("#prog-cards .prog-card").forEach((b) => b.classList.toggle("active", b.dataset.id === id));
  const ex = exempleChoisi();
  $("#contexte-exemple").hidden = !ex;
  $("#contexte-perso").hidden = !!ex;
  $("#alert").hidden = true;
  if (!ex) return;
  $("#ctx-titre").textContent = ex.nom;
  $("#ctx-domaine").textContent = ex.domaine;
  $("#ctx-signature").textContent = ex.signature;
  $("#ctx-spec").innerHTML = markdown(ex.spec);
  $("#version-select").innerHTML = ex.versions.map((v) => `<option value="${esc(v.id)}">${esc(v.nom)}</option>`).join("");
  $("#version-select").value = ex.versions.at(-1).id;
  majDescription();
}

function majDescription() {
  const ex = exempleChoisi();
  const v = ex && ex.versions.find((x) => x.id === $("#version-select").value);
  $("#version-desc").textContent = v ? v.desc : "";
  $("#version-desc").hidden = true;
}

function majSpec() {
  const ex = state.exemples.find((e) => e.id === $("#spec-exemple").value);
  if (!ex) return;
  $("#spec-version").innerHTML = ex.versions.map((v) => `<option value="${esc(v.id)}">${esc(v.nom)}</option>`).join("");
  $("#spec-content").innerHTML = markdown(ex.spec);
  afficherCodeSpec();
}
const exempleCourant = (sel) => state.exemples.find((e) => e.id === $(sel).value);

/* ---------------------------------------------------------------- Parcours : navigation */
function allerA(n) {
  state.ecran = Math.min(6, Math.max(1, n));
  $$(".ecran").forEach((e) => e.classList.toggle("actif", Number(e.dataset.ecran) === state.ecran));
  $$("#etapes li").forEach((li) => li.classList.toggle("vue", Number(li.dataset.n) === state.ecran));
  majNav();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function majNav() {
  const n = state.ecran;
  $("#btn-prec").disabled = n === 1;
  const suiv = $("#btn-suiv");
  suiv.hidden = n === 6;
  $("span", suiv).textContent = "Suivant";
  suiv.classList.toggle("pulse", state.pret.has(n) && state.pret.has(n + 1));
}

function marquerPret(n) {
  state.pret.add(n);
  const ecran = $(`.ecran[data-ecran="${n}"]`);
  $(".attente", ecran).hidden = true;
  $(".contenu", ecran).hidden = false;
  $(`#etapes li[data-n="${n}"]`).classList.add("pret");
  majNav();
}

function etape(id, statut, duree) {
  const n = ETAPE_ECRAN[id];
  if (!n) return;
  const li = $(`#etapes li[data-n="${n}"]`);
  li.classList.remove("encours", "fait", "saute");
  li.classList.add({ en_cours: "encours", termine: "fait", ignore: "saute" }[statut] || "");
  $("small", li).textContent = { en_cours: "En cours", termine: duree != null ? `Terminé · ${sec(duree)}` : "Terminé", ignore: "Non nécessaire" }[statut] || "En attente";
}

function reinitialiserParcours() {
  Object.assign(state, { journal: [], cas: new Map(), verdict: null, correction: null, resume: null, analyse: null,
    pret: new Set(), vus: 0, nbDesacc: 0, exemplesDesacc: [], tousDesacc: [] });

  $("#alert-parcours").hidden = true;
  $$("#etapes li").forEach((li) => { li.className = ""; $("small", li).textContent = "En attente"; });
  $$(".ecran").forEach((e) => { $(".attente", e).hidden = false; $(".contenu", e).hidden = true; });
  ["#e3-exemples", "#mosaic", "#tbl-desacc", "#list-manuels", "#e4-defauts", "#e5-diagnostics", "#diff", "#verif"].forEach((s) => ($(s).innerHTML = ""));
  $("#e5-grille").hidden = false;
  $("#e4-synthese").hidden = true;
  majDonut();
  renderJournal();
  allerA(1);
}

/* ---------------------------------------------------------------- Écran 1 : cas de test */
function renderEcran1(analyse, techniques, total) {
  $("#e1-total").textContent = total;
  $("#e1-techniques").innerHTML = techniques.map((t) => {
    return `<div class="tech-card ${t.ia ? "" : "hasard"}"><span class="tc-nb">${t.nb_cas}</span><span class="tc-nom">${esc(t.nom)}</span></div>`;
  }).join("");
  const amb = analyse.ambiguites || [];
  $("#e1-amb-liste").innerHTML = amb.map((a) => `<li>${esc(a)}</li>`).join("") || "<li>Aucune ambiguïté relevée.</li>";
  const td = analyse.table_decision;
  const ok = td && Array.isArray(td.conditions) && Array.isArray(td.colonnes) && td.colonnes.length;
  $("#e1-decision-bloc").hidden = !ok;
  if (ok) {
    const vf = (v) => (v === true || v === "true" ? "V" : v === false || v === "false" ? "F" : v == null ? "–" : esc(v));
    $("#e1-decision").innerHTML =
      `<tr><th>Condition</th>${td.colonnes.map((_, i) => `<th>R${i + 1}</th>`).join("")}</tr>` +
      td.conditions.map((c, ci) => `<tr><td>${esc(c)}</td>${td.colonnes.map((col) => `<td class="mono">${vf((col.valeurs || [])[ci])}</td>`).join("")}</tr>`).join("") +
      `<tr><td><b>Résultat</b></td>${td.colonnes.map((col) => `<td class="small">${esc(col.action)}</td>`).join("")}</tr>`;
  }
  marquerPret(1);
}

/* ---------------------------------------------------------------- Écran 2 : jumeau */
function renderEcran2(code, choix) {
  const lignes = (c) => c.trim().split("\n").length;
  $("#e2-prog-meta").textContent = `${lignes(state.source)} lignes · développeur`;
  $("#e2-jum-meta").textContent = `${lignes(code)} lignes · IA`;
  $("#e2-choix").innerHTML = choix.map((c) => `<li>${esc(c)}</li>`).join("");
  renderCode($("#e2-code-prog"), state.source);
  renderCode($("#e2-code-jum"), code);
  marquerPret(2);
}

/* ---------------------------------------------------------------- Écran 3 : comparaison */
const CIRC = 2 * Math.PI * 50;
function majDonut() {
  const ok = state.vus - state.nbDesacc, ko = state.nbDesacc, total = Math.max(1, state.cas.size);
  const lOk = (CIRC * ok) / total, lKo = (CIRC * ko) / total;
  $("#arc-ok").setAttribute("stroke-dasharray", `${lOk} ${CIRC}`);
  $("#arc-ko").setAttribute("stroke-dasharray", `${lKo} ${CIRC}`);
  $("#arc-ko").setAttribute("stroke-dashoffset", `${-lOk}`);
  $("#donut-val").textContent = state.vus;
  $("#donut-ok").textContent = ok;
  $("#donut-ko").textContent = ko;
}

const nomTechnique = (id) => (state.techniques.find((x) => x.id === id) || { nom: id }).nom;

function preparerComparaison(liste) {
  liste.forEach((c) => state.cas.set(c.id, c));
  $("#mosaic").innerHTML = liste.map((c) =>
    `<i class="sq" id="sq-${c.id}" title="Cas ${c.id} · ${esc(entreesTexte(c.entrees))}"></i>`).join("");
  $("#tbl-desacc").innerHTML = `<tr><th class="num">Cas</th><th>Entrées</th><th>Programme</th><th>Jumeau</th><th>Technique</th></tr>`;
  $("#exec-count").textContent = `0 / ${liste.length}`;
  majDonut();
  marquerPret(3);
}

function ajouterResultats(lot, desaccords) {
  lot.forEach((r) => { const e = $(`#sq-${r.id}`); if (e) e.className = `sq ${r.ok ? "sq-ok" : "sq-ko"}`; });
  state.vus += lot.length;
  $("#exec-bar").style.width = `${(100 * state.vus) / state.cas.size}%`;
  $("#exec-count").textContent = `${state.vus} / ${state.cas.size}`;
  desaccords.forEach((d) => {
    state.nbDesacc++;
    state.tousDesacc.push(d);
    $("#tbl-desacc").insertAdjacentHTML("beforeend", `<tr><td class="num">${d.id}</td><td class="mono">${esc(entreesTexte(d.entrees))}</td>
      <td class="cell-ko">${esc(d.programme)}</td><td class="cell-ok">${esc(d.jumeau)}</td>
      <td>${d.techniques.map((t) => `<span class="chip">${esc(COURT[t] || t)}</span>`).join("")}</td></tr>`);
    if (state.exemplesDesacc.length < 2) {
      state.exemplesDesacc.push(d);
      $("#e3-exemples").insertAdjacentHTML("beforeend", `<div class="desacc-card"><div class="dc-in">${esc(entreesTexte(d.entrees))}</div>
        <div class="dc-row"><div><div class="dc-lbl">Programme</div><div class="dc-val cell-ko">${esc(d.programme)}</div></div>
        <div><div class="dc-lbl">Jumeau</div><div class="dc-val cell-ok">${esc(d.jumeau)}</div></div></div></div>`);
    }
  });
  $("#desacc-count").textContent = state.nbDesacc;
  majDonut();
}

const carteDesaccord = (d) => `<div class="desacc-card"><div class="dc-in">${esc(entreesTexte(d.entrees))}</div>
  <div class="dc-row"><div><div class="dc-lbl">Programme</div><div class="dc-val cell-ko">${esc(d.programme)}</div></div>
  <div><div class="dc-lbl">Jumeau</div><div class="dc-val cell-ok">${esc(d.jumeau)}</div></div></div></div>`;

function exemplesVaries(liste, n = 2) {
  // Des désaccords de natures différentes, en commençant par deux résultats chiffrés qui diffèrent
  // (les plus parlants), puis un côté en erreur ; dans chaque groupe, des techniques différentes.
  const nature = (d) => (/Error/.test(d.programme) ? 2 : 0) + (/Error/.test(d.jumeau) ? 1 : 0);
  const groupes = [0, 1, 2, 3].map((k) => liste.filter((d) => nature(d) === k)).filter((g) => g.length);
  const choix = [], techniques = new Set();
  while (choix.length < n && groupes.some((g) => g.length)) {
    for (const g of groupes) {
      if (choix.length >= n || !g.length) continue;
      const i = Math.max(0, g.findIndex((d) => !techniques.has(d.techniques[0])));
      const [d] = g.splice(i, 1);
      techniques.add(d.techniques[0]);
      choix.push(d);
    }
  }
  return choix;
}

function finComparaison() {
  if (state.nbDesacc) $("#e3-exemples").innerHTML = exemplesVaries(state.tousDesacc).map(carteDesaccord).join("");
  if (!state.nbDesacc) {
    $("#e3-exemples").innerHTML = `<div class="callout">Aucun désaccord.</div>`;
  }
}

function renderTestsManuels(tm) {
  $("#list-manuels").innerHTML = !tm
    ? `<li><span class="muted">Pas de tests manuels pour du code fourni.</span></li>`
    : tm.details.map((t) => `<li><span class="st ${t.ok ? "ok" : "ko"}">${t.ok ? ICON_OK : ICON_KO}</span><span>${esc(t.nom)}${t.ok ? "" : `<span class="msg">${esc(t.message)}</span>`}</span></li>`).join("");
}

/* ---------------------------------------------------------------- Écran 4 : arbitre */
function renderEcran4(defauts, synthese, analyses, total) {
  const prog = defauts.filter((d) => d.coupable === "programme").length;
  $("#e4-synthese").innerHTML = total == null ? esc(synthese)
    : `L'arbitre a examiné <b>${analyses}</b> désaccords représentatifs sur ${total} et retenu <b>${plural(prog, "défaut du programme", "défauts du programme")}</b>. ${esc(synthese)}`;
  $("#e4-defauts").innerHTML = defauts.map((d) => `
    <article class="defect ${d.coupable === "programme" ? esc(d.gravite) : esc(d.coupable)}">
      <div class="defect-rail"></div>
      <div class="defect-body">
        <div class="defect-top">
          <span class="defect-title">${esc(d.titre)}</span>
          <span class="badge accent">${esc(d.regle)}</span>
          ${d.coupable === "programme" ? `<span class="badge ${GRAVITE[d.gravite] ?? ""}">${esc(d.gravite)}</span>`
            : `<span class="badge">${COUPABLE[d.coupable] || esc(d.coupable)}</span>`}
        </div>
        <dl class="defect-meta">
          <div><dt>Attendu</dt><dd class="cell-ok">${esc(d.attendu_exemple)}</dd></div>
          <div><dt>Obtenu</dt><dd class="cell-ko">${esc(d.obtenu_exemple)}</dd></div>
        </dl>
      </div>
    </article>`).join("");
  marquerPret(4);
}

/* ---------------------------------------------------------------- Écran 5 : docteur */
function renderEcran5(c) {
  $("#e5-diagnostics").innerHTML = (c.diagnostics || []).map((d) => `
    <div class="card">
      <div class="card-title">${esc(d.defaut)} ${d.ligne ? `<span class="tag">ligne ${esc(d.ligne)}</span>` : ""}</div>
      <div class="chain">
        <div class="chain-box"><h4>Erreur</h4><p>${esc(d.erreur)}</p></div>
        <div class="chain-arrow">${ARROW}</div>
        <div class="chain-box"><h4>Défaut</h4><p>${esc(d.defaut_code)}</p></div>
        <div class="chain-arrow">${ARROW}</div>
        <div class="chain-box"><h4>Défaillance</h4><p>${esc(d.defaillance)}</p></div>
      </div>
    </div>`).join("");
  renderDiff($("#diff"), c.diff);
  const plus = c.diff.filter((d) => d.t === "ajout").length, moins = c.diff.filter((d) => d.t === "retrait").length;
  $("#diff-stats").textContent = `−${moins} / +${plus}`;
  const v = c.verification, tm = v.tests_manuels;
  const ligne = (lbl, sub, ok, total) => `<div class="verif-row"><div><span class="lbl">${lbl}</span></div>
    <span class="badge ${ok === total ? "ok" : "ko"}">${ok} / ${total}</span></div>`;
  $("#verif").innerHTML =
    ligne("Test de confirmation", "Le bug a disparu : les cas qui échouaient sont maintenant justes", v.confirmation[0], v.confirmation[1]) +
    ligne("Test de régression", "Rien n'est cassé : les cas qui marchaient marchent toujours", v.regression[0], v.regression[1]) +
    (tm ? ligne("Tests manuels", "La suite écrite à la main passe toujours", tm.reussis, tm.total) : "") +
    `<div class="verif-status ${v.accepte ? "ok" : "ko"}">${v.accepte ? "Correction acceptée" : "Correction refusée"}</div>`;
  marquerPret(5);
}

function ecranSansObjet(n, texte) {
  if (n === 4) { $("#e4-synthese").textContent = texte; $("#e4-synthese").hidden = false; $("#e4-defauts").innerHTML = ""; }
  if (n === 5) { $("#e5-diagnostics").innerHTML = `<div class="callout">${esc(texte)}</div>`; $("#e5-grille").hidden = true; }
  marquerPret(n);
}

/* ---------------------------------------------------------------- Écran 6 : résultat */
function renderEcran6(r) {
  let icone, titre, texte;
  if (!r.nb_desaccords) {
    icone = "ok"; titre = "Aucun défaut détecté";
    texte = `Le programme et son jumeau donnent la même réponse sur les ${r.nb_cas} cas de test.`;
  } else if (!r.nb_defauts_programme) {
    icone = "neutral"; titre = "Aucun défaut du programme";
    texte = "Les désaccords viennent du jumeau ou d'une règle ambiguë : aucune correction n'est nécessaire.";
  } else if (r.corrige) {
    icone = "ok"; titre = `${plural(r.nb_defauts_programme, "défaut trouvé et corrigé", "défauts trouvés et corrigés")}`;
    texte = "La correction a été validée par les tests de confirmation et de régression.";
  } else {
    icone = "ko"; titre = `${plural(r.nb_defauts_programme, "défaut trouvé", "défauts trouvés")}, correction refusée`;
    texte = "La correction proposée n'a pas passé toutes les vérifications : le code d'origine est conservé.";
  }
  $("#verdict").innerHTML = `<div class="verdict-icon ${icone}">${icone === "ko" ? '<svg viewBox="0 0 20 20"><path d="M6 6l8 8M14 6l-8 8"/></svg>' : '<svg viewBox="0 0 20 20"><path d="M5 10.5l3.2 3.2L15 7"/></svg>'}</div>
    <div><h3>${esc(titre)}</h3>${r.tests_manuels_avant && !r.tests_manuels_avant.echecs && r.nb_defauts_programme
      ? `<p class="verdict-cle">Les tests manuels n'avaient rien détecté.</p>` : ""}</div>
    <a class="btn" href="#rapport">Ouvrir le rapport</a>`;

  const tm = r.tests_manuels_avant;
  const tuileManuels = tm
    ? `<div class="tuile"><div class="t-lbl">Tests manuels</div><div class="t-val">${tm.echecs} bug${tm.echecs > 1 ? "s" : ""} détecté${tm.echecs > 1 ? "s" : ""}</div></div>`
    : `<div class="tuile"><div class="t-lbl">Tests manuels</div><div class="t-val">–</div></div>`;
  const tuileVT = `<div class="tuile accent"><div class="t-lbl">VeriTwin</div><div class="t-val">${plural(r.nb_defauts_programme, "défaut trouvé", "défauts trouvés")}</div></div>`;
  const vt = r.verite_apres;
  const tuileVerite = vt
    ? `<div class="tuile"><div class="t-lbl">Bugs réellement cachés</div><div class="t-val">${r.bugs_injectes.length}</div></div>`
    : `<div class="tuile"><div class="t-lbl">Correction</div><div class="t-val">${r.corrige ? "Validée" : "–"}</div></div>`;
  $("#e6-tuiles").innerHTML = tuileManuels + tuileVT + tuileVerite;

  const max = Math.max(1, ...r.techniques.map((t) => t.nb_desaccords));
  $("#tech-bars").innerHTML = `<div class="bars">` +
    r.techniques.map((t) => `<div class="bar-row"><span>${esc(t.nom)}</span>
      <div class="bar-track"><div class="bar-fill ${t.ia ? "" : "grey"}" style="width:${(100 * t.nb_desaccords) / max}%"></div></div>
      <span class="bar-val">${t.nb_desaccords} / ${t.nb_cas}</span></div>`).join("") + `</div>`;

  if (state.verdict) renderEcran4(r.defauts, r.synthese_arbitre, state.verdict.analyses, state.verdict.total);
  marquerPret(6);
  renderRapport();
}

/* ---------------------------------------------------------------- Lancement de l'analyse */
async function urlAnalyse() {
  const ex = exempleChoisi();
  if (ex) return `/api/analyse?exemple=${encodeURIComponent(ex.id)}&version=${encodeURIComponent($("#version-select").value)}`;
  const r = await fetch("/api/perso", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ spec: $("#perso-spec").value, code: $("#perso-code").value }) });
  const d = await r.json();
  if (!r.ok) throw new Error(d.erreur || "Code refusé.");
  return `/api/analyse?perso=${encodeURIComponent(d.cle)}`;
}

async function lancerAnalyse() {
  if (state.running) return;
  $("#alert").hidden = true;
  let url;
  try { url = await urlAnalyse(); } catch (err) { afficherErreur("#alert", err.message); return; }
  state.running = true;
  $("#accueil").hidden = true;
  $("#parcours").hidden = false;
  reinitialiserParcours();
  $("#btn-nouvelle").disabled = true;

  const es = new EventSource(url);
  const fin = () => { es.close(); state.running = false; $("#btn-nouvelle").disabled = false; };
  es.onmessage = (m) => {
    const e = JSON.parse(m.data);
    switch (e.type) {
      case "debut":
        state.source = e.source; state.techniques = e.techniques; renderRoles(e.roles);
        $("#parcours-titre").textContent = e.sujet.nom;
        $("#parcours-sous-titre").innerHTML = `<span class="mono">${esc(e.sujet.signature)}</span> · ${esc(e.version.nom)}`; break;
      case "etape":
        etape(e.id, e.statut, e.duree);
        if (e.id === "execution" && e.statut === "termine") finComparaison();
        if (e.id === "arbitre" && e.statut === "ignore") ecranSansObjet(4, "Aucun désaccord : il n'y a rien à juger.");
        if (e.id === "docteur" && e.statut === "ignore") ecranSansObjet(5, "Aucun défaut du programme : il n'y a rien à réparer.");
        break;
      case "journal": state.journal.push(e.entree); renderJournal(); break;
      case "analyse": state.analyse = e.data; break;
      case "cas_concus": renderEcran1(state.analyse || {}, e.techniques, e.total); break;
      case "jumeau": renderEcran2(e.code, e.choix || []); break;
      case "cas": preparerComparaison(e.liste); break;
      case "resultats": ajouterResultats(e.lot, e.desaccords); break;
      case "tests_manuels": renderTestsManuels(e.data); break;
      case "verdict": state.verdict = e; renderEcran4(e.defauts, e.synthese, e.analyses, e.total); break;
      case "correction": state.correction = e; renderEcran5(e); break;
      case "synthese": state.resume = e.data; renderEcran6(e.data); break;
      case "fin": fin(); if (state.ecranFinal) allerA(state.ecranFinal); break;
      case "erreur": fin(); afficherErreur("#alert-parcours", e.message);
        $$("#etapes li.encours").forEach((li) => { li.classList.remove("encours"); $("small", li).textContent = "Interrompu"; }); break;
    }
  };
  es.onerror = () => { if (state.running) { fin(); afficherErreur("#alert-parcours", "La connexion avec le serveur a été interrompue."); } };
}

/* ---------------------------------------------------------------- Journal IA */
function renderJournal() {
  $("#nav-journal-count").textContent = state.journal.length;
  const box = $("#journal-list");
  if (!state.journal.length) {
    box.innerHTML = `<div class="empty card"><div class="empty-title">Aucun appel pour l'instant</div><p>Le journal se remplit pendant une analyse.</p></div>`;
    return;
  }
  const src = { live: ["ok", "En direct"], cache: ["accent", "Cache"], "démo": ["warn", "Démo"] };
  box.innerHTML = state.journal.map((j) => {
    const [cls, lbl] = src[j.source] || ["", j.source];
    return `<details class="log"><summary><span class="n">#${j.n}</span><span class="role">${ROLES[j.role] || esc(j.role)}</span>
      <span>${esc(j.etape)}</span><span class="mono muted">${esc(j.fournisseur)} / ${esc(j.modele)}</span>
      <span class="badge ${cls}">${lbl}</span><span class="dur">${String(j.duree).replace(".", ",")} s</span></summary>
      <div class="log-body"><div><h4>Consigne envoyée</h4><pre>${esc(j.prompt)}</pre></div><div><h4>Réponse reçue</h4><pre>${esc(j.reponse)}</pre></div></div></details>`;
  }).join("");
}

/* ---------------------------------------------------------------- Banc d'évaluation */
function lancerBanc() {
  const btn = $("#btn-banc"); if (btn.disabled) return;
  btn.disabled = true; $("span", btn).textContent = "Banc en cours";
  $("#alert-banc").hidden = true; $("#banc-progress").hidden = false; $("#banc-kpis").hidden = true; $("#banc-chart-card").hidden = true;
  state.journal = []; renderJournal();
  const lignes = [];
  let versions = [], techniques = [];
  const es = new EventSource(`/api/banc?exemple=${encodeURIComponent($("#banc-exemple").value)}`);
  const fin = () => { es.close(); btn.disabled = false; $("span", btn).textContent = "Relancer le banc"; };

  const tete = () => `<tr><th>Version</th><th>Bugs injectés</th><th>Tests manuels</th><th class="th-group">VeriTwin</th><th>Corrigé</th>
    ${techniques.map((t) => `<th title="${esc(t.nom)}">${esc(COURT[t.id] || t.nom)}</th>`).join("")}<th class="num">Durée</th></tr>`;
  const marque = (b) => (b ? '<span class="yes" title="oui"></span>' : '<span class="no" title="non"></span>');

  const dessiner = (enCours) => {
    $("#tbl-banc").innerHTML = tete() + versions.map((v) => {
      const l = lignes.find((x) => x.id === v.id);
      const nom = `<div class="v-id">${esc(v.id)}</div><div class="v-nom">${esc(v.nom.split(" — ")[1] || "")}</div>`;
      if (!l) return `<tr class="${v.id === enCours ? "running" : ""}"><td>${nom}</td><td class="muted">${v.id === enCours ? "Analyse en cours" : "En attente"}</td>${"<td></td>".repeat(3 + techniques.length)}<td></td></tr>`;
      return `<tr><td>${nom}</td><td>${l.bugs.length ? l.bugs.map((b) => `<span class="chip" title="${esc(b.titre)}">${esc(b.id)} · ${esc(b.regle)}</span>`).join("") : '<span class="muted">aucun</span>'}</td>
        <td>${marque(l.manuels_detecte)}</td><td>${marque(l.veritwin_detecte)}</td><td>${l.bugs.length ? marque(l.corrige) : '<span class="muted small">–</span>'}</td>
        ${techniques.map((t) => `<td>${marque(l.techniques[t.id])}</td>`).join("")}<td class="num">${String(l.duree).replace(".", ",")} s</td></tr>`;
    }).join("");
  };

  es.onmessage = (m) => {
    const e = JSON.parse(m.data);
    switch (e.type) {
      case "debut_banc": versions = e.versions; techniques = e.techniques; state.techniques = techniques; renderRoles(e.roles);
        $("#banc-status").textContent = "Conception des tests et génération du jumeau…"; dessiner(); break;
      case "journal": state.journal.push(e.entree); renderJournal(); break;
      case "banc_version": $("#banc-status").textContent = `Analyse de ${e.id}`; dessiner(e.id); break;
      case "banc_ligne": lignes.push(e.data); dessiner();
        $("#banc-bar").style.width = `${(100 * lignes.length) / versions.length}%`;
        $("#banc-count").textContent = `${lignes.length} / ${versions.length}`; break;
      case "fin_banc": fin(); $("#banc-status").textContent = `Terminé · ${e.appels_ia} appels à l'IA`; resumeBanc(lignes, techniques); break;
      case "erreur": fin(); afficherErreur("#alert-banc", e.message); break;
    }
  };
  es.onerror = () => { if (btn.disabled) { fin(); afficherErreur("#alert-banc", "La connexion avec le serveur a été interrompue."); } };
}

function resumeBanc(lignes, techniques) {
  const bug = lignes.filter((l) => l.bugs.length), ref = lignes.filter((l) => !l.bugs.length);
  const n = bug.length;
  const compte = (f) => bug.filter(f).length;
  $("#banc-kpis").hidden = false;
  $("#banc-k-manuels").textContent = `${compte((l) => l.manuels_detecte)} / ${n}`;
  $("#banc-k-vt").textContent = `${compte((l) => l.veritwin_detecte)} / ${n}`;
  $("#banc-k-corr").textContent = `${compte((l) => l.corrige)} / ${n}`;
  const fp = ref.filter((l) => l.veritwin_detecte).length;
  $("#banc-k-fp").textContent = fp; $("#banc-k-fp").className = `kpi-value ${fp ? "ko" : "ok"}`;

  const series = [["Tests manuels", compte((l) => l.manuels_detecte), true], ["VeriTwin (toutes techniques)", compte((l) => l.veritwin_detecte), false],
    ...techniques.map((t) => [t.nom, compte((l) => l.techniques[t.id]), !t.ia])];
  $("#banc-chart-card").hidden = false;
  $("#banc-chart").innerHTML = `<div class="bars">${series.map(([nom, v, gris]) => `<div class="bar-row"><span>${esc(nom)}</span>
    <div class="bar-track"><div class="bar-fill ${gris ? "grey" : ""}" style="width:${(100 * v) / Math.max(1, n)}%"></div></div>
    <span class="bar-val">${v} / ${n}</span></div>`).join("")}</div>`;
}

/* ---------------------------------------------------------------- Spécification */
let ongletSpec = "source";
async function afficherCodeSpec() {
  const vid = $("#spec-version").value;
  $("#spec-version-wrap").hidden = ongletSpec !== "source";
  const ex = exempleCourant("#spec-exemple");
  if (ongletSpec === "manuels") {
    $("#spec-code-title").textContent = "tests_manuels.py";
    renderCode($("#spec-code"), ex.tests_manuels);
    return;
  }
  $("#spec-code-title").textContent = "Code source";
  const r = await fetch(`/api/source/${encodeURIComponent(ex.id)}/${encodeURIComponent(vid)}`);
  renderCode($("#spec-code"), (await r.json()).source);
}

/* ---------------------------------------------------------------- Rapport */
function renderRapport() {
  const r = state.resume;
  if (!r) return;
  const v = r.verification, tmA = r.tests_manuels_avant;
  const prog = r.defauts.filter((d) => d.coupable === "programme");
  const autres = r.defauts.filter((d) => d.coupable !== "programme");
  $("#report").innerHTML = `
    <div class="report-head">
      <div><h1>Rapport de synthèse de tests</h1><div class="r-sub">${esc(r.sujet.nom)} · ${esc(r.version.nom)} · ${esc(r.date)}</div></div>
      <img src="/static/logo.svg" alt="">
    </div>

    <h2>1. Contexte</h2>
    <p>Objet de test : ${esc(r.sujet.domaine.toLowerCase())}, fonction <code>${esc(r.sujet.signature)}</code>, version ${esc(r.version.id)} (${esc(r.version.desc)}). Base de test : la spécification fournie.</p>
    <p>Méthode : test différentiel. Un jumeau, écrit par l'IA à partir de la seule spécification, sert d'oracle ; chaque désaccord est arbitré, puis corrigé et vérifié par des tests de confirmation et de régression.</p>
    <table class="table"><tr><th>Rôle</th><th>Modèle</th></tr>${Object.entries(r.roles || {}).map(([k, d]) => `<tr><td>${ROLES[k] || esc(k)}</td><td class="mono">${esc(d)}</td></tr>`).join("")}</table>

    <h2>2. Résultats</h2>
    <div class="r-grid">
      <div class="r-kpi"><b>${r.nb_cas}</b><span>cas de test exécutés</span></div>
      <div class="r-kpi"><b>${r.nb_desaccords}</b><span>désaccords observés</span></div>
      <div class="r-kpi"><b>${r.nb_defauts_programme}</b><span>défauts confirmés</span></div>
      <div class="r-kpi"><b>${tmA ? `${tmA.reussis}/${tmA.total}` : "–"}</b><span>tests manuels réussis</span></div>
    </div>
    <table class="table" style="margin-top:14px"><tr><th>Technique</th><th class="num">Cas</th><th class="num">Désaccords révélés</th></tr>
      ${r.techniques.map((t) => `<tr><td>${esc(t.nom)}</td><td class="num">${t.nb_cas}</td><td class="num">${t.nb_desaccords}</td></tr>`).join("")}</table>

    <h2>3. Défauts</h2>
    ${prog.length ? `<table class="table"><tr><th>Défaut</th><th>Règle</th><th>Gravité</th><th class="num">Cas</th></tr>
      ${prog.map((d) => `<tr><td><b>${esc(d.titre)}</b><div class="small muted">${esc(d.explication)}</div></td><td>${esc(d.regle)}</td><td>${esc(d.gravite)}</td><td class="num">${d.cas.length}</td></tr>`).join("")}</table>`
      : "<p>Aucun défaut du programme n'a été confirmé.</p>"}
    ${autres.length ? `<p>Écarts non imputables au programme : ${autres.map((d) => `${esc(d.titre)} (${COUPABLE[d.coupable] || esc(d.coupable)})`).join(" ; ")}.</p>` : ""}

    <h2>4. Corrections et vérification</h2>
    ${v ? `<table class="table">
      <tr><td>Test de confirmation</td><td class="num">${v.confirmation[0]} / ${v.confirmation[1]}</td></tr>
      <tr><td>Test de régression</td><td class="num">${v.regression[0]} / ${v.regression[1]}</td></tr>
      ${v.tests_manuels ? `<tr><td>Tests manuels après correction</td><td class="num">${v.tests_manuels.reussis} / ${v.tests_manuels.total}</td></tr>` : ""}
      <tr><td><b>Décision</b></td><td class="num"><b>${v.accepte ? "Correction acceptée" : "Correction refusée"}</b></td></tr></table>`
      : "<p>Aucune correction n'était nécessaire.</p>"}

    <h2>5. Conclusion</h2>
    <p>${r.nb_defauts_programme
      ? `VeriTwin a confirmé ${plural(r.nb_defauts_programme, "défaut", "défauts")} ${r.corrige ? "et produit une correction validée par les tests" : "; la correction proposée n'a pas été validée"}.${tmA ? ` Les tests manuels ${tmA.echecs ? "avaient également détecté une anomalie" : "n'avaient détecté aucune anomalie"}.` : ""}`
      : "Aucun défaut du programme n'a été confirmé sur les cas exécutés."}
      ${r.verite_apres ? `Vérification indépendante : le code final est identique à la version de référence sur ${r.verite_apres[0]} / ${r.verite_apres[1]} cas.` : ""}</p>
    <p class="small muted">Analyse réalisée en ${String(r.duree).replace(".", ",")} s avec ${r.appels_ia} appels à l'IA. Les tests montrent la présence de défauts, pas leur absence.</p>`;
}

/* ---------------------------------------------------------------- Mode « site web » */
const PRESETS = [
  { id: "sauce-pb", nom: "SauceDemo · utilisateur à problèmes", desc: "Boutique d'entraînement des testeurs, avec de vrais bugs",
    url: "https://www.saucedemo.com/", ident: "problem_user", mdp: "secret_sauce", consignes: "Connexion, catalogue, tri, panier et commande" },
  { id: "sauce-std", nom: "SauceDemo · utilisateur normal", desc: "La même boutique, en principe sans bug",
    url: "https://www.saucedemo.com/", ident: "standard_user", mdp: "secret_sauce", consignes: "Connexion, catalogue, tri, panier et commande" },
  { id: "autre", nom: "Autre site", desc: "Votre propre application web", url: "", ident: "", mdp: "", consignes: "" },
];
const web = { running: false, captures: {}, nbScenarios: 0, debut: 0 };

function renderPresets() {
  $("#web-presets").innerHTML = PRESETS.map((p) => `<button class="prog-card" data-id="${p.id}"><span class="pc-nom">${esc(p.nom)}</span>
    <span class="pc-dom">${esc(p.desc)}</span></button>`).join("");
  $$("#web-presets .prog-card").forEach((b) => b.addEventListener("click", () => choisirPreset(b.dataset.id)));
  choisirPreset("sauce-pb");
}

function choisirPreset(id) {
  const p = PRESETS.find((x) => x.id === id);
  $$("#web-presets .prog-card").forEach((b) => b.classList.toggle("active", b.dataset.id === id));
  $("#web-url").value = p.url; $("#web-id").value = p.ident; $("#web-mdp").value = p.mdp; $("#web-consignes").value = p.consignes;
  if (id === "autre") $("#web-url").focus();
}

function phaseWeb(texte, fini = false) {
  $("#web-phase").textContent = texte;
  $("#web-spin").hidden = fini;
}

function iconeScenario(statut) {
  if (statut === "reussi") return '<svg viewBox="0 0 10 10"><path d="M2 5.2l2 2 4-4.4"/></svg>';
  if (statut === "echec") return '<svg viewBox="0 0 10 10"><path d="M3 3l4 4M7 3l-4 4"/></svg>';
  return "";
}

function renderPlan(scenarios) {
  web.nbScenarios = scenarios.length;
  $("#web-nb-sc").textContent = scenarios.length;
  $("#web-scenarios").innerHTML = scenarios.map((s) => `<li id="sc-${s.id}" title="${esc(s.attendu)}"><span class="sc-ico"></span>
    <span>${esc(s.titre)}</span><span class="sc-nb"></span></li>`).join("");
}

function majScenario(e) {
  const li = $(`#sc-${e.id}`);
  if (!li) return;
  li.className = e.statut;
  $(".sc-ico", li).innerHTML = iconeScenario(e.statut);
  if (e.nb_bugs) $(".sc-nb", li).textContent = plural(e.nb_bugs, "bug", "bugs");
  if (e.statut === "en_cours") phaseWeb(`Scénario ${e.id} sur ${web.nbScenarios} : ${e.titre}`);
}

function ajouterBugWeb(b) {
  web.captures[b.id] = b.capture;
  const ul = $("#web-bugs");
  if (!$("li .grav", ul)) ul.innerHTML = "";
  ul.insertAdjacentHTML("afterbegin", `<li><span class="grav ${esc(b.gravite)}"></span><span>${esc(b.titre)}</span></li>`);
  $("#web-nb-bugs").textContent = Object.keys(web.captures).length;
}

function renderRapportWeb(d) {
  const reussis = d.scenarios.filter((s) => s.statut === "reussi").length;
  const min = Math.floor(d.duree / 60), s = d.duree % 60;
  $("#web-chiffres").innerHTML = `
    <div class="tuile"><div class="t-lbl">Scénarios testés</div><div class="t-val">${d.scenarios.length}</div></div>
    <div class="tuile"><div class="t-lbl">Réussis</div><div class="t-val">${reussis} / ${d.scenarios.length}</div></div>
    <div class="tuile accent"><div class="t-lbl">Bugs trouvés</div><div class="t-val">${d.bugs.length}</div></div>
    <div class="tuile"><div class="t-lbl">Durée</div><div class="t-val">${min ? `${min} min ` : ""}${s} s</div></div>`;
  $("#web-script").href = `/api/web/script/${d.id}`;
  $("#web-script-info").textContent = `${d.script_lignes} lignes · pytest + Playwright · à relancer après chaque modification du site`;
  const ordre = { critique: 0, majeure: 1, mineure: 2 };
  $("#web-bug-cartes").innerHTML = d.bugs.length ? [...d.bugs].sort((a, b) => ordre[a.gravite] - ordre[b.gravite]).map((b) => `
    <article class="bug-carte">
      <img src="data:image/jpeg;base64,${web.captures[b.id] || ""}" alt="Capture au moment du bug">
      <div>
        <h3><span class="grav ${esc(b.gravite)}"></span>${esc(b.titre)} <span class="badge ${GRAVITE[b.gravite] ?? ""}">${esc(b.gravite)}</span>
          ${b.source === "automatique" ? '<span class="badge">détection automatique</span>' : ""}</h3>
        <div class="bc-sc">${esc(b.scenario)}</div>
        <dl><dt>Attendu</dt><dd class="txt-ok">${esc(b.attendu)}</dd><dt>Obtenu</dt><dd class="txt-ko">${esc(b.obtenu)}</dd></dl>
        ${b.etapes.length ? `<details><summary>Étapes pour reproduire</summary><ol>${b.etapes.map((x) => `<li>${esc(x)}</li>`).join("")}</ol></details>` : ""}
      </div>
    </article>`).join("") : `<div class="callout">Aucun bug trouvé sur les scénarios testés.</div>`;
  $$("#web-bug-cartes img").forEach((img) => img.addEventListener("click", () => {
    const z = document.createElement("div");
    z.className = "zoom"; z.innerHTML = `<img src="${img.src}" alt="">`;
    z.addEventListener("click", () => z.remove());
    document.body.appendChild(z);
  }));
  $("#web-rapport").hidden = false;
}

async function lancerWeb() {
  if (web.running) return;
  $("#web-alert").hidden = true;
  let d;
  try {
    const r = await fetch("/api/web/preparer", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: $("#web-url").value.trim(), identifiant: $("#web-id").value, mot_de_passe: $("#web-mdp").value,
        consignes: $("#web-consignes").value, visible: $("#web-visible").checked }) });
    if (r.status === 404) throw new Error("Le serveur utilise une ancienne version : arrêtez-le (Ctrl + C) puis relancez « python app.py ».");
    d = await r.json();
    if (!r.ok) throw new Error(d.erreur || "Impossible de lancer le test.");
  } catch (err) {
    afficherErreur("#web-alert", err.message.includes("Failed to fetch") ? "Le serveur VeriTwin ne répond pas : lancez « python app.py »." : err.message);
    return;
  }

  Object.assign(web, { running: true, captures: {}, nbScenarios: 0, debut: Date.now() });
  state.journal = []; renderJournal();
  $("#web-accueil").hidden = true; $("#web-live").hidden = false; $("#web-rapport").hidden = true; $("#web-alert-live").hidden = true;
  $("#web-titre").textContent = $("#web-url").value.trim().replace(/^https?:\/\//, "").replace(/\/$/, "");
  $("#web-ecran").removeAttribute("src"); $("#web-ecran-vide").hidden = false;
  $("#web-scenarios").innerHTML = `<li class="muted small">L'agent découvre le site…</li>`; $("#web-nb-sc").textContent = "";
  $("#web-bugs").innerHTML = `<li class="muted small">Aucun pour l'instant.</li>`; $("#web-nb-bugs").textContent = "0";
  $("#web-action").textContent = ""; $("#web-pensee").textContent = "Préparation…";
  $("#web-nouveau").disabled = true;
  phaseWeb("Ouverture du navigateur");

  const es = new EventSource(`/api/web?cle=${encodeURIComponent(d.cle)}`);
  const fin = () => { es.close(); web.running = false; $("#web-nouveau").disabled = false; };
  es.onmessage = (m) => {
    const e = JSON.parse(m.data);
    switch (e.type) {
      case "etape":
        if (e.id === "explorer" && e.statut === "en_cours") phaseWeb("Découverte du site et préparation des scénarios");
        if (e.id === "rapport" && e.statut === "en_cours") phaseWeb("Rédaction du rapport");
        break;
      case "capture":
        $("#web-ecran").src = `data:image/jpeg;base64,${e.image}`; $("#web-ecran-vide").hidden = true;
        $("#web-urlbar").textContent = e.url; break;
      case "pensee": if (e.texte) $("#web-pensee").textContent = e.texte; break;
      case "action": $("#web-action").textContent = e.erreur ? `${e.description} : échec` : e.description; break;
      case "plan": renderPlan(e.scenarios); break;
      case "scenario": majScenario(e); break;
      case "bug": ajouterBugWeb(e.bug); break;
      case "journal": state.journal.push(e.entree); renderJournal(); break;
      case "synthese": renderRapportWeb(e.data); break;
      case "fin": fin(); phaseWeb("Test terminé", true); $("#web-action").textContent = ""; break;
      case "erreur": fin(); phaseWeb("Test interrompu", true); afficherErreur("#web-alert-live", e.message); break;
    }
  };
  es.onerror = () => { if (web.running) { fin(); phaseWeb("Test interrompu", true); afficherErreur("#web-alert-live", "La connexion avec le serveur a été interrompue."); } };
}

/* ---------------------------------------------------------------- Démarrage */
$("#btn-run").addEventListener("click", lancerAnalyse);
$("#web-run").addEventListener("click", lancerWeb);
$("#web-nouveau").addEventListener("click", () => { if (!web.running) { $("#web-live").hidden = true; $("#web-accueil").hidden = false; } });
renderPresets();
$("#btn-nouvelle").addEventListener("click", () => { if (!state.running) { $("#parcours").hidden = true; $("#accueil").hidden = false; } });
$("#btn-prec").addEventListener("click", () => allerA(state.ecran - 1));
$("#btn-suiv").addEventListener("click", () => allerA(state.ecran + 1));
$$("#etapes li").forEach((li) => li.addEventListener("click", () => allerA(Number(li.dataset.n))));
document.addEventListener("keydown", (e) => {
  const enParcours = $("#page-analyse").classList.contains("active") && !$("#parcours").hidden;
  if (!enParcours || ["TEXTAREA", "INPUT", "SELECT"].includes(document.activeElement.tagName)) return;
  if (e.key === "ArrowRight") allerA(state.ecran + 1);
  if (e.key === "ArrowLeft") allerA(state.ecran - 1);
});
$("#btn-banc").addEventListener("click", lancerBanc);
$("#btn-print").addEventListener("click", () => window.print());
$("#version-select").addEventListener("change", majDescription);
$("#spec-exemple").addEventListener("change", majSpec);
$("#spec-version").addEventListener("change", afficherCodeSpec);
$$(".tab").forEach((t) => t.addEventListener("click", () => {
  $$(".tab").forEach((x) => x.classList.toggle("active", x === t));
  ongletSpec = t.dataset.tab; afficherCodeSpec();
}));
showPage(location.hash.slice(1) || "web");
chargerConfig().then(() => {
  // Liens directs, pratiques pour préparer une démonstration :
  //   /?exemple=notes&run=v2.0-rc           lance l'analyse
  //   /?exemple=notes&run=v2.0-rc&ecran=4   et affiche l'écran 4 à la fin
  //   /?banc=1                              lance le banc d'évaluation
  const q = new URLSearchParams(location.search);
  if (q.get("exemple") && state.exemples.some((e) => e.id === q.get("exemple"))) choisirProgramme(q.get("exemple"));
  if (q.get("ecran")) state.ecranFinal = Number(q.get("ecran"));
  const run = q.get("run"), ex = exempleChoisi();
  if (run && ex && ex.versions.some((v) => v.id === run)) { $("#version-select").value = run; majDescription(); lancerAnalyse(); }
  if (q.has("banc")) { showPage("banc"); lancerBanc(); }
  if (q.get("web") && PRESETS.some((p) => p.id === q.get("web"))) { showPage("web"); choisirPreset(q.get("web")); lancerWeb(); }
}).catch(() => afficherErreur("#alert", "Impossible de contacter le serveur VeriTwin."));
