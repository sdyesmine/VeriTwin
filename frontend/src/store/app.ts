import { create } from "zustand";
import { chargerConfig } from "../lib/api";
import type { Config, EntreeJournal } from "../lib/types";

export type Page = "accueil" | "web" | "analyse" | "projet" | "banc" | "journal" | "rapport";
const PAGES: Page[] = ["accueil", "web", "analyse", "projet", "banc", "journal", "rapport"];
const pageDuHash = (): Page => {
  const h = location.hash.slice(1) as Page;
  return PAGES.includes(h) ? h : "accueil";
};

export interface EntreeHistorique {
  id: string;
  type: "web" | "code" | "banc";
  titre: string;
  detail: string;
  date: string;
  statut: "ok" | "ko" | "neutre";
  resultat: string;
  /** Paramètres pour relancer la même vérification */
  relance?: { exemple?: string; version?: string; preset?: string; url?: string; identifiant?: string; consignes?: string };
}

const CLE_HISTO = "vt-historique";
const lireHisto = (): EntreeHistorique[] => {
  try { return JSON.parse(localStorage.getItem(CLE_HISTO) || "[]"); } catch { return []; }
};

interface AppState {
  page: Page;
  config: Config | null;
  erreurConfig: string | null;
  roles: Record<string, string>;
  journal: EntreeJournal[];
  theme: "light" | "dark";
  historique: EntreeHistorique[];
  aller: (p: Page) => void;
  init: () => Promise<Config | null>;
  setRoles: (r: Record<string, string>) => void;
  viderJournal: () => void;
  ajouterJournal: (e: EntreeJournal) => void;
  basculerTheme: () => void;
  ajouterHistorique: (e: Omit<EntreeHistorique, "id" | "date">) => void;
  effacerHistorique: () => void;
}

export const useApp = create<AppState>((set, get) => ({
  page: pageDuHash(),
  config: null,
  erreurConfig: null,
  roles: {},
  journal: [],
  theme: document.documentElement.dataset.theme === "dark" ? "dark" : "light",
  historique: lireHisto(),

  aller: (p) => {
    if (location.hash.slice(1) !== p) history.pushState(null, "", `#${p}`);
    set({ page: p });
    window.scrollTo({ top: 0 });
  },

  init: async () => {
    window.addEventListener("popstate", () => set({ page: pageDuHash() }));
    try {
      const c = await chargerConfig();
      set({ config: c, roles: c.roles, erreurConfig: null });
      return c;
    } catch (e) {
      set({ erreurConfig: (e as Error).message });
      return null;
    }
  },

  setRoles: (r) => set({ roles: r }),
  viderJournal: () => set({ journal: [] }),
  ajouterJournal: (e) => set({ journal: [...get().journal, e] }),

  basculerTheme: () => {
    const t = get().theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = t;
    try { localStorage.setItem("vt-theme", t); } catch { /* stockage indisponible */ }
    set({ theme: t });
  },

  ajouterHistorique: (e) => {
    const entree: EntreeHistorique = { ...e, id: Math.random().toString(36).slice(2), date: new Date().toISOString() };
    const h = [entree, ...get().historique].slice(0, 30);
    try { localStorage.setItem(CLE_HISTO, JSON.stringify(h)); } catch { /* stockage indisponible */ }
    set({ historique: h });
  },
  effacerHistorique: () => {
    try { localStorage.removeItem(CLE_HISTO); } catch { /* stockage indisponible */ }
    set({ historique: [] });
  },
}));
