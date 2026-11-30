import type { Entrees, LigneDiff } from "./types";

export const esc = (v: unknown) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export const plural = (n: number, s: string, p: string) => `${n} ${n > 1 ? p : s}`;
export const sec = (d: number) => `${String(d).replace(".", ",")} s`;

export const ROLES: Record<string, string> = { testeur: "Testeur", jumeau: "Jumeau", arbitre: "Arbitre", docteur: "Docteur" };
export const TACHES: Record<string, string> = {
  testeur: "Concevoir les cas de test et relever les ambiguïtés",
  jumeau: "Réécrire le programme depuis la spécification",
  arbitre: "Décider qui a tort à chaque désaccord",
  docteur: "Diagnostiquer et corriger le défaut",
};
export const COURT: Record<string, string> = { partitions: "Partitions", limites: "Limites", decision: "Décision", erreur: "Erreur", hasard: "Hasard" };
export const COUPABLE: Record<string, string> = { programme: "Programme en cause", jumeau: "Jumeau en cause", specification: "Spécification ambiguë" };

/** Valeurs d'entrée écrites à la manière de Python : total=60, vip=False */
export const entreesTexte = (e: Entrees) =>
  Object.entries(e).map(([k, v]) =>
    `${k}=${typeof v === "string" ? JSON.stringify(v) : v === null ? "None" : v === true ? "True" : v === false ? "False" : v}`).join(", ");

/* ---------------------------------------------------------------- Code coloré */
const KW = /\b(def|return|if|elif|else|for|in|while|import|from|as|raise|not|and|or|True|False|None|try|except|with|lambda|class|pass|break|continue|is)\b/;
const TOKEN = /("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|#[^\n]*|\b(?:def|return|if|elif|else|for|in|while|import|from|as|raise|not|and|or|True|False|None|try|except|with|lambda|class|pass|break|continue|is)\b|\b\d+(?:\.\d+)?\b)/g;

export function highlight(code: string) {
  let out = "", last = 0;
  code.replace(TOKEN, (m: string, _g: string, idx: number) => {
    out += esc(code.slice(last, idx));
    const cls = m[0] === "#" ? "tk-com" : (m[0] === '"' || m[0] === "'") ? "tk-str" : /\d/.test(m[0]) ? "tk-num" : KW.test(m) ? "tk-kw" : "";
    out += m.split("\n").map((p) => `<span class="${cls}">${esc(p)}</span>`).join("\n");
    last = idx + m.length;
    return m;
  });
  return out + esc(code.slice(last));
}

export function codeHtml(code: string) {
  const lignes = highlight(code.replace(/\s+$/, "")).split("\n");
  return `<table class="code-table">${lignes.map((l, i) => `<tr><td class="ln">${i + 1}</td><td class="src">${l || " "}</td></tr>`).join("")}</table>`;
}

export function diffHtml(diff: LigneDiff[]) {
  return `<table class="code-table">${diff.map((d) => {
    const signe = d.t === "ajout" ? "+" : d.t === "retrait" ? "−" : "";
    const texte = d.t === "info" ? esc(d.texte) : highlight(d.texte.slice(1));
    return `<tr class="${d.t}"><td class="sign">${signe}</td><td class="src">${texte || " "}</td></tr>`;
  }).join("")}</table>`;
}

/** Markdown minimal des cahiers des charges : titres, listes, gras, code. */
export function markdown(md: string) {
  const inline = (t: string) => esc(t).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>");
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

export const dureeTexte = (s: number) => {
  const min = Math.floor(s / 60), r = Math.round(s % 60);
  return min ? `${min} min ${r} s` : `${r} s`;
};

export const dateCourte = (iso: string) => {
  const d = new Date(iso);
  const auj = new Date();
  const heure = d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  if (d.toDateString() === auj.toDateString()) return `Aujourd'hui, ${heure}`;
  return `${d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" })}, ${heure}`;
};

export const NOMS_LANGAGES: Record<string, string> = {
  python: "Python", javascript: "JavaScript", typescript: "TypeScript", java: "Java", csharp: "C#",
  go: "Go", rust: "Rust", c: "C", cpp: "C++", php: "PHP", ruby: "Ruby", kotlin: "Kotlin", swift: "Swift",
  dart: "Dart", scala: "Scala", lua: "Lua", r: "R",
};
