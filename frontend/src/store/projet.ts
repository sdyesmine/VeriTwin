import { create } from "zustand";
import { toast } from "sonner";
import { postJson } from "../lib/api";
import { plural } from "../lib/format";
import type { FonctionProjet, ProjetImporte } from "../lib/types";
import { useAnalyse } from "./analyse";
import { useApp } from "./app";

export type SourceProjet = "github" | "zip" | "local";
export const cleFonction = (fichier: string, fonction: string) => `${fichier}::${fonction}`;

/** Cahier des charges de départ : la docstring de la fonction, que l'utilisateur complète. */
const specDepuisDoc = (f: FonctionProjet) => (f.doc.trim() ? `Fonction ${f.signature_typee}\n\n${f.doc.trim()}\n` : "");

interface ProjetState {
  source: SourceProjet;
  url: string;
  chemin: string;
  chargement: boolean;
  erreur: string | null;

  projet: ProjetImporte | null;
  filtre: string;
  langage: string;          // filtre par langage ("" = tous)
  voirTests: boolean;
  selection: { fichier: string; fonction: string } | null;
  specs: Record<string, string>;   // cahier des charges saisi pour chaque fonction (gardé si on change de fonction)
  erreurLancer: string | null;
  preparation: boolean;

  set: (p: Partial<ProjetState>) => void;
  importer: (archive?: File) => Promise<void>;
  choisir: (fichier: string, fonction: string) => void;
  setSpec: (texte: string) => void;
  lancer: () => Promise<void>;
  fermer: () => void;
}

async function envoyerArchive(f: File): Promise<ProjetImporte> {
  const corps = new FormData();
  corps.append("archive", f);
  let r: Response;
  try {
    r = await fetch("/api/projet/zip", { method: "POST", body: corps });
  } catch {
    throw new Error("Le serveur VeriTwin ne répond pas : lancez « python app.py ».");
  }
  if (r.status === 404) throw new Error("Le serveur utilise une ancienne version : arrêtez-le (Ctrl + C) puis relancez « python app.py ».");
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.erreur || "Archive refusée.");
  return d;
}

export const useProjet = create<ProjetState>((set, get) => ({
  source: "github", url: "", chemin: "", chargement: false, erreur: null,
  projet: null, filtre: "", langage: "", voirTests: false, selection: null, specs: {}, erreurLancer: null, preparation: false,

  set: (p) => set(p),

  importer: async (archive) => {
    const s = get();
    if (s.chargement) return;
    set({ chargement: true, erreur: null });
    try {
      let p: ProjetImporte;
      if (s.source === "zip") {
        if (!archive) throw new Error("Choisissez une archive .zip.");
        p = await envoyerArchive(archive);
      } else if (s.source === "github") {
        if (!s.url.trim()) throw new Error("Indiquez l'adresse du dépôt GitHub.");
        p = await postJson<ProjetImporte>("/api/projet/github", { url: s.url.trim() }, "Dépôt refusé.");
      } else {
        p = await postJson<ProjetImporte>("/api/projet/local", { chemin: s.chemin }, "Chemin refusé.");
      }
      // Sélection de départ : une fonction documentée, exécutable, hors fichiers de tests ; sinon la première trouvée
      const executables = new Set(p.langages.filter((l) => l.executable).map((l) => l.id));
      const candidats = p.fichiers.filter((f) => !f.test && executables.has(f.langage)).flatMap((f) => f.fonctions.map((fn) => ({ f, fn })));
      const depart = candidats.find((c) => c.fn.doc) || candidats[0];
      const specs: Record<string, string> = {};
      for (const f of p.fichiers) for (const fn of f.fonctions) specs[cleFonction(f.fichier, fn.nom)] = specDepuisDoc(fn);
      set({ projet: p, specs, filtre: "", langage: "", erreurLancer: null, selection: depart ? { fichier: depart.f.fichier, fonction: depart.fn.nom } : null });
      toast.success("Projet importé", { description: `${p.nom} : ${plural(p.nb_fonctions, "fonction testable", "fonctions testables")}` });
    } catch (e) {
      set({ erreur: (e as Error).message });
    } finally {
      set({ chargement: false });
    }
  },

  choisir: (fichier, fonction) => set({ selection: { fichier, fonction }, erreurLancer: null }),

  setSpec: (texte) => {
    const sel = get().selection;
    if (sel) set({ specs: { ...get().specs, [cleFonction(sel.fichier, sel.fonction)]: texte } });
  },

  lancer: async () => {
    const { projet, selection, specs, preparation } = get();
    if (!projet || !selection || preparation || useAnalyse.getState().running) return;
    set({ preparation: true, erreurLancer: null });
    try {
      const d = await postJson<{ cle: string }>(`/api/projet/${encodeURIComponent(projet.cle)}/preparer`, {
        fichier: selection.fichier, fonction: selection.fonction, spec: specs[cleFonction(selection.fichier, selection.fonction)] || "",
      }, "Fonction refusée.");
      useAnalyse.getState().demarrer(`/api/analyse?perso=${encodeURIComponent(d.cle)}`, "projet", `${projet.nom} · ${selection.fichier}`);
      useApp.getState().aller("analyse");
    } catch (e) {
      set({ erreurLancer: (e as Error).message });
    } finally {
      set({ preparation: false });
    }
  },

  fermer: () => set({ projet: null, selection: null, specs: {}, erreur: null, erreurLancer: null }),
}));
