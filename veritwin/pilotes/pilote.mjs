// Pilote JavaScript / TypeScript de VeriTwin (même rôle que child_runner.py pour Python).
// Usage : node pilote.mjs <fichier à charger> <nom de la fonction>   (cas en JSON sur l'entrée standard)
// Le fichier chargé est une copie du fichier testé, à laquelle VeriTwin a ajouté une ligne qui expose
// la fonction dans globalThis.__veritwin__ : la fonction n'a donc pas besoin d'être exportée.
// Réponse : une ligne « __VERITWIN__{json} » (le module testé peut écrire ce qu'il veut à côté).
import { pathToFileURL } from "node:url";

const [, , fichier, nom] = process.argv;
let entree = "";
for await (const morceau of process.stdin) entree += morceau;
const demande = JSON.parse(entree);

function repondre(obj) {
  process.stdout.write("\n__VERITWIN__" + JSON.stringify(obj) + "\n", () => process.exit(0));
}

function normaliser(v, profondeur = 0) {
  if (profondeur > 50) return String(v);
  if (v === undefined || v === null) return null;
  if (typeof v === "number") {
    if (Number.isNaN(v)) return "nan";
    if (!Number.isFinite(v)) return v > 0 ? "inf" : "-inf";
    return Number.isInteger(v) ? v : Math.round(v * 1e9) / 1e9;
  }
  if (typeof v === "bigint") return Number(v);
  if (typeof v === "boolean" || typeof v === "string") return v;
  if (typeof v === "function" || typeof v === "symbol") return String(v);
  if (v instanceof Date) return v.toISOString();
  if (Array.isArray(v) || ArrayBuffer.isView(v)) return Array.from(v, (x) => normaliser(x, profondeur + 1));
  if (v instanceof Set) return [...v].map((x) => normaliser(x, profondeur + 1)).sort((a, b) => (JSON.stringify(a) < JSON.stringify(b) ? -1 : 1));
  if (v instanceof Map) return Object.fromEntries([...v].map(([k, x]) => [String(k), normaliser(x, profondeur + 1)]));
  return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, normaliser(x, profondeur + 1)]));
}

let fonction;
try {
  await import(pathToFileURL(fichier).href);
  fonction = globalThis.__veritwin__;
  if (typeof fonction !== "function") throw new Error(`« ${nom} » n'est pas une fonction`);
} catch (e) {
  repondre({ erreur_chargement: `${e?.name || "Error"}: ${e?.message ?? e}` });
}

if (fonction) {
  const resultats = [];
  for (const args of demande.cas) {
    try {
      let r = fonction(...args);
      if (r && typeof r.then === "function") r = await r;
      resultats.push({ valeur: normaliser(r) });
    } catch (e) {
      const nomErreur = e instanceof Error ? e.constructor?.name || e.name : typeof e === "string" ? "Error" : "Throw";
      resultats.push({ exception: nomErreur, message: String(e?.message ?? e).slice(0, 120) });
    }
  }
  repondre({ resultats });
}
