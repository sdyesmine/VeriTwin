import { create } from "zustand";
import { toast } from "sonner";
import { ecouter, postJson } from "../lib/api";
import { plural } from "../lib/format";
import type { BugWeb, Evenement, RapportWeb, ScenarioWeb } from "../lib/types";
import { useApp } from "./app";

export const PRESETS = [
  { id: "sauce-pb", nom: "SauceDemo, utilisateur à problèmes", desc: "Boutique d'entraînement des testeurs, avec de vrais bugs",
    url: "https://www.saucedemo.com/", ident: "problem_user", mdp: "secret_sauce", consignes: "Connexion, catalogue, tri, panier et commande" },
  { id: "sauce-std", nom: "SauceDemo, utilisateur normal", desc: "La même boutique, en principe sans bug",
    url: "https://www.saucedemo.com/", ident: "standard_user", mdp: "secret_sauce", consignes: "Connexion, catalogue, tri, panier et commande" },
];

/** Carte « Un autre site » : formulaire vide, pour tester n'importe quelle adresse. */
export const AUTRE = "autre";

interface WebState {
  vue: "form" | "live";
  preset: string | null;
  url: string; identifiant: string; motDePasse: string; consignes: string; visible: boolean;
  erreurForm: string | null;

  running: boolean;
  fini: boolean;
  phase: string;
  titre: string;
  capture: string | null;
  urlCourante: string;
  pensee: string;
  action: string;
  scenarios: ScenarioWeb[] | null;
  bugs: BugWeb[];
  rapport: RapportWeb | null;
  erreur: string | null;

  set: (p: Partial<WebState>) => void;
  choisirPreset: (id: string) => void;
  lancer: () => Promise<void>;
}

let fermer: (() => void) | null = null;

export const useWeb = create<WebState>((set, get) => ({
  vue: "form", preset: null, url: "", identifiant: "", motDePasse: "", consignes: "", visible: false, erreurForm: null,
  running: false, fini: false, phase: "", titre: "", capture: null, urlCourante: "", pensee: "", action: "",
  scenarios: null, bugs: [], rapport: null, erreur: null,

  set: (p) => set(p),
  choisirPreset: (id) => {
    const p = PRESETS.find((x) => x.id === id);
    if (p) set({ preset: id, url: p.url, identifiant: p.ident, motDePasse: p.mdp, consignes: p.consignes, erreurForm: null });
    else if (id === AUTRE) set({ preset: AUTRE, url: "", identifiant: "", motDePasse: "", consignes: "", erreurForm: null });
  },

  lancer: async () => {
    const s = get();
    if (s.running) return;
    set({ erreurForm: null });
    let d: { cle: string };
    try {
      d = await postJson("/api/web/preparer", { url: s.url.trim(), identifiant: s.identifiant, mot_de_passe: s.motDePasse,
        consignes: s.consignes, visible: s.visible }, "Impossible de lancer le test.");
    } catch (e) {
      set({ erreurForm: (e as Error).message });
      return;
    }

    const app = useApp.getState();
    app.viderJournal();
    set({
      vue: "live", running: true, fini: false, phase: "Ouverture du navigateur", capture: null, urlCourante: "",
      titre: s.url.trim().replace(/^https?:\/\//, "").replace(/\/$/, ""), pensee: "Préparation…", action: "",
      scenarios: null, bugs: [], rapport: null, erreur: null,
    });
    const debut = Date.now();
    const fin = (phase: string) => { fermer?.(); fermer = null; set({ running: false, fini: true, phase, action: "" }); };
    const majScenario = (id: number, p: Partial<ScenarioWeb>) =>
      set({ scenarios: (get().scenarios || []).map((x) => (x.id === id ? { ...x, ...p } : x)) });

    fermer = ecouter(`/api/web?cle=${encodeURIComponent(d.cle)}`, (e: Evenement) => {
      switch (e.type) {
        case "etape":
          if (e.id === "explorer" && e.statut === "en_cours") set({ phase: "Découverte du site et préparation des scénarios" });
          if (e.id === "rapport" && e.statut === "en_cours") set({ phase: "Rédaction du rapport" });
          break;
        case "capture": set({ capture: e.image, urlCourante: e.url }); break;
        case "pensee": if (e.texte) set({ pensee: e.texte }); break;
        case "action": set({ action: e.erreur ? `${e.description} : échec` : e.description }); break;
        case "plan": set({ scenarios: e.scenarios.map((x: ScenarioWeb) => ({ ...x, statut: "attente" })) }); break;
        case "scenario":
          majScenario(e.id, { statut: e.statut, nb_bugs: e.nb_bugs });
          if (e.statut === "en_cours") set({ phase: `Scénario ${e.id} sur ${(get().scenarios || []).length} : ${e.titre}` });
          break;
        case "bug": set({ bugs: [e.bug, ...get().bugs] }); break;
        case "journal": app.ajouterJournal(e.entree); break;
        case "synthese": {
          const r: RapportWeb = e.data;
          set({ rapport: r });
          const ok = r.scenarios.filter((x) => x.statut === "reussi").length;
          app.ajouterHistorique({
            type: "web", titre: get().titre, detail: get().identifiant || "Sans identifiant",
            statut: r.bugs.length ? "ko" : "ok",
            resultat: `${plural(r.bugs.length, "bug", "bugs")}, ${ok}/${r.scenarios.length} scénarios réussis`,
            relance: { preset: PRESETS.some((p) => p.id === get().preset) ? get().preset! : undefined, url: get().url, identifiant: get().identifiant, consignes: get().consignes },
          });
          break;
        }
        case "fin": {
          fin("Test terminé");
          const r = get().rapport;
          toast.success("Test du site terminé", { description: r ? `${plural(r.bugs.length, "bug trouvé", "bugs trouvés")} en ${Math.round((Date.now() - debut) / 1000)} s` : undefined });
          break;
        }
        case "erreur":
          fin("Test interrompu");
          set({ erreur: e.message });
          toast.error("Test interrompu", { description: e.message });
          break;
      }
    }, () => {
      if (get().running) { fin("Test interrompu"); set({ erreur: "La connexion avec le serveur a été interrompue." }); }
    });
  },
}));
