import { create } from "zustand";
import { toast } from "sonner";
import { ecouter, postJson } from "../lib/api";
import { plural } from "../lib/format";
import type { AnalyseIA, Cas, Correction, Defaut, Desaccord, Evenement, Synthese, TableDecision, Technique } from "../lib/types";
import { useApp } from "./app";

export type StatutEtape = "attente" | "encours" | "fait" | "saute" | "interrompu";
export interface Etape { statut: StatutEtape; duree?: number }

const ETAPE_ECRAN: Record<string, number> = { testeur: 1, jumeau: 2, execution: 3, arbitre: 4, docteur: 5, synthese: 6 };
const etapesVides = (): Record<number, Etape> => Object.fromEntries([1, 2, 3, 4, 5, 6].map((n) => [n, { statut: "attente" }]));

interface AnalyseState {
  vue: "choix" | "parcours";
  choix: string;            // id d'exemple, ou "perso"
  version: string;
  persoSpec: string;
  persoCode: string;
  erreurChoix: string | null;
  /** D'où vient le programme analysé : page « Du code » ou page « Un projet » */
  origine: "code" | "projet";
  detail: string;

  running: boolean;
  erreur: string | null;
  sujet: { nom: string; signature: string; langage?: string } | null;
  source: string;
  techniques: Technique[];
  etapes: Record<number, Etape>;
  pret: number[];
  ecran: number;
  ecranFinal: number | null;

  e1: { total: number; techniques: Technique[]; ambiguites: string[]; table: TableDecision | null } | null;
  e2: { code: string; choix: string[] } | null;
  cas: Cas[];
  resultats: Record<number, boolean>;
  vus: number;
  desaccords: Desaccord[];
  comparaisonFinie: boolean;
  e4: { defauts: Defaut[]; synthese: string; analyses?: number; total?: number } | null;
  e4Vide: string | null;
  e5: Correction | null;
  e5Vide: string | null;
  resume: Synthese | null;

  setChoix: (id: string, versionParDefaut?: string) => void;
  set: (p: Partial<AnalyseState>) => void;
  allerA: (n: number) => void;
  lancer: () => Promise<void>;
  /** Démarre l'analyse d'un flux déjà préparé par le serveur (utilisé aussi par la page « Un projet ») */
  demarrer: (url: string, origine: "code" | "projet", detail: string) => void;
}

let fermer: (() => void) | null = null;
let analyseIA: AnalyseIA = {};

export const useAnalyse = create<AnalyseState>((set, get) => ({
  vue: "choix", choix: "", version: "", persoSpec: "", persoCode: "", erreurChoix: null, origine: "code", detail: "",
  running: false, erreur: null, sujet: null, source: "", techniques: [], etapes: etapesVides(),
  pret: [], ecran: 1, ecranFinal: null,
  e1: null, e2: null, cas: [], resultats: {}, vus: 0, desaccords: [], comparaisonFinie: false,
  e4: null, e4Vide: null, e5: null, e5Vide: null, resume: null,

  setChoix: (id, versionParDefaut) => set({ choix: id, erreurChoix: null, ...(versionParDefaut ? { version: versionParDefaut } : {}) }),
  set: (p) => set(p),
  allerA: (n) => { set({ ecran: Math.min(6, Math.max(1, n)) }); window.scrollTo({ top: 0, behavior: "smooth" }); },

  lancer: async () => {
    const s = get();
    if (s.running) return;
    set({ erreurChoix: null });
    let url: string;
    try {
      if (s.choix !== "perso") {
        url = `/api/analyse?exemple=${encodeURIComponent(s.choix)}&version=${encodeURIComponent(s.version)}`;
      } else {
        const d = await postJson<{ cle: string }>("/api/perso", { spec: s.persoSpec, code: s.persoCode }, "Code refusé.");
        url = `/api/analyse?perso=${encodeURIComponent(d.cle)}`;
      }
    } catch (e) {
      set({ erreurChoix: (e as Error).message });
      return;
    }
    get().demarrer(url, "code", s.choix === "perso" ? "Code personnel" : s.version);
  },

  demarrer: (url, origine, detail) => {
    if (get().running) return;
    const s = get();
    const app = useApp.getState();
    app.viderJournal();
    analyseIA = {};
    set({
      vue: "parcours", origine, detail, running: true, erreur: null, sujet: null, source: "", techniques: [], etapes: etapesVides(),
      pret: [], ecran: 1, e1: null, e2: null, cas: [], resultats: {}, vus: 0, desaccords: [], comparaisonFinie: false,
      e4: null, e4Vide: null, e5: null, e5Vide: null, resume: null,
    });

    const pret = (n: number) => set({ pret: [...new Set([...get().pret, n])] });
    const etape = (id: string, statut: string, duree?: number) => {
      const n = ETAPE_ECRAN[id];
      if (!n) return;
      const st = ({ en_cours: "encours", termine: "fait", ignore: "saute" } as Record<string, StatutEtape>)[statut] || "attente";
      set({ etapes: { ...get().etapes, [n]: { statut: st, duree } } });
    };
    const fin = () => { fermer?.(); fermer = null; set({ running: false }); };

    fermer = ecouter(url, (e: Evenement) => {
      switch (e.type) {
        case "debut":
          set({ source: e.source, techniques: e.techniques, sujet: { nom: e.sujet.nom, signature: e.sujet.signature, langage: e.sujet.langage } });
          app.setRoles(e.roles);
          break;
        case "etape":
          etape(e.id, e.statut, e.duree);
          if (e.id === "execution" && e.statut === "termine") set({ comparaisonFinie: true });
          if (e.id === "arbitre" && e.statut === "ignore") { set({ e4Vide: "Aucun désaccord : il n'y a rien à juger." }); pret(4); }
          if (e.id === "docteur" && e.statut === "ignore") { set({ e5Vide: "Aucun défaut du programme : il n'y a rien à réparer." }); pret(5); }
          break;
        case "journal": app.ajouterJournal(e.entree); break;
        case "analyse": analyseIA = e.data || {}; break;
        case "cas_concus": {
          const td = analyseIA.table_decision;
          const ok = td && Array.isArray(td.conditions) && Array.isArray(td.colonnes) && td.colonnes.length;
          set({ e1: { total: e.total, techniques: e.techniques, ambiguites: analyseIA.ambiguites || [], table: ok ? td! : null } });
          pret(1);
          break;
        }
        case "jumeau": set({ e2: { code: e.code, choix: e.choix || [] } }); pret(2); break;
        case "cas": set({ cas: e.liste }); pret(3); break;
        case "resultats": {
          const r = { ...get().resultats };
          for (const x of e.lot) r[x.id] = x.ok;
          set({ resultats: r, vus: get().vus + e.lot.length, desaccords: [...get().desaccords, ...e.desaccords] });
          break;
        }
        case "verdict": set({ e4: { defauts: e.defauts, synthese: e.synthese, analyses: e.analyses, total: e.total } }); pret(4); break;
        case "correction": set({ e5: e as unknown as Correction }); pret(5); break;
        case "synthese": {
          const r: Synthese = e.data;
          const e4 = get().e4;
          set({ resume: r, e4: e4 ? { ...e4, defauts: r.defauts, synthese: r.synthese_arbitre } : e4 });
          pret(6);
          const n = r.nb_defauts_programme;
          useApp.getState().ajouterHistorique({
            type: "code", titre: r.sujet.nom, detail,
            statut: !n ? "ok" : r.corrige ? "ok" : "ko",
            resultat: !r.nb_desaccords ? "Aucun défaut" : !n ? "Aucun défaut du programme"
              : r.corrige ? `${plural(n, "défaut corrigé", "défauts corrigés")}` : `${plural(n, "défaut", "défauts")}, correction refusée`,
            relance: origine === "code" && s.choix !== "perso" ? { exemple: s.choix, version: s.version } : undefined,
          });
          break;
        }
        case "fin": {
          fin();
          const f = get().ecranFinal;
          if (f) set({ ecran: f, ecranFinal: null });
          const r = get().resume;
          toast.success("Vérification terminée", { description: r ? `${r.sujet.nom} : ${plural(r.nb_defauts_programme, "défaut trouvé", "défauts trouvés")}` : undefined });
          break;
        }
        case "erreur": {
          fin();
          const et = { ...get().etapes };
          for (const k of Object.keys(et)) if (et[+k].statut === "encours") et[+k] = { statut: "interrompu" };
          set({ erreur: e.message, etapes: et });
          toast.error("Vérification interrompue", { description: e.message });
          break;
        }
      }
    }, () => {
      if (get().running) { fin(); set({ erreur: "La connexion avec le serveur a été interrompue." }); }
    });
  },
}));
