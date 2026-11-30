import { create } from "zustand";
import { toast } from "sonner";
import { ecouter } from "../lib/api";
import type { Evenement, LigneBanc, Technique, Version } from "../lib/types";
import { useApp } from "./app";

interface BancState {
  exemple: string;
  running: boolean;
  fini: boolean;
  versions: Version[];
  techniques: Technique[];
  lignes: LigneBanc[];
  enCours: string | null;
  statut: string;
  erreur: string | null;
  set: (p: Partial<BancState>) => void;
  lancer: () => void;
}

let fermer: (() => void) | null = null;

export const useBanc = create<BancState>((set, get) => ({
  exemple: "", running: false, fini: false, versions: [], techniques: [], lignes: [], enCours: null, statut: "", erreur: null,
  set: (p) => set(p),

  lancer: () => {
    if (get().running) return;
    const app = useApp.getState();
    app.viderJournal();
    set({ running: true, fini: false, versions: [], techniques: [], lignes: [], enCours: null, statut: "Connexion au serveur…", erreur: null });
    const fin = () => { fermer?.(); fermer = null; set({ running: false, enCours: null }); };

    fermer = ecouter(`/api/banc?exemple=${encodeURIComponent(get().exemple)}`, (e: Evenement) => {
      switch (e.type) {
        case "debut_banc":
          set({ versions: e.versions, techniques: e.techniques, statut: "Conception des tests et génération du jumeau…" });
          app.setRoles(e.roles);
          break;
        case "journal": app.ajouterJournal(e.entree); break;
        case "banc_version": set({ enCours: e.id, statut: `Analyse de ${e.id}` }); break;
        case "banc_ligne": set({ lignes: [...get().lignes, e.data] }); break;
        case "fin_banc": {
          fin();
          set({ fini: true, statut: `Terminé, ${e.appels_ia} appels à l'IA` });
          const { lignes, exemple } = get();
          const bug = lignes.filter((l) => l.bugs.length);
          const det = bug.filter((l) => l.veritwin_detecte).length;
          const fp = lignes.filter((l) => !l.bugs.length && l.veritwin_detecte).length;
          const nom = app.config?.exemples.find((x) => x.id === exemple)?.nom || exemple;
          app.ajouterHistorique({
            type: "banc", titre: `Banc ${nom}`, detail: `${lignes.length} versions`,
            statut: det === bug.length && !fp ? "ok" : "ko",
            resultat: `${det}/${bug.length} versions boguées détectées${fp ? `, ${fp} fausse alerte` : ""}`,
            relance: { exemple },
          });
          toast.success("Banc d'évaluation terminé", { description: `${det} versions boguées détectées sur ${bug.length}` });
          break;
        }
        case "erreur":
          fin();
          set({ erreur: e.message });
          toast.error("Banc interrompu", { description: e.message });
          break;
      }
    }, () => {
      if (get().running) { fin(); set({ erreur: "La connexion avec le serveur a été interrompue." }); }
    });
  },
}));
