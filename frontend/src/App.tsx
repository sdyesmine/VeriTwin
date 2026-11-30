import { useEffect, useRef } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Toaster } from "sonner";
import { Sidebar } from "./components/Sidebar";
import { useApp } from "./store/app";
import { useAnalyse } from "./store/analyse";
import { useBanc } from "./store/banc";
import { PRESETS, useWeb } from "./store/web";
import { Accueil } from "./pages/Accueil";
import { PageWeb } from "./pages/Web";
import { PageCode } from "./pages/Code";
import { PageProjet } from "./pages/Projet";
import { PageBanc } from "./pages/Banc";
import { PageJournal } from "./pages/Journal";
import { PageRapport } from "./pages/Rapport";

export function App() {
  const page = useApp((s) => s.page);
  const theme = useApp((s) => s.theme);
  const demarre = useRef(false);

  useEffect(() => {
    if (demarre.current) return;
    demarre.current = true;
    useWeb.getState().choisirPreset(PRESETS[0].id);
    useApp.getState().init().then((c) => {
      if (!c) return;
      const ex = c.exemples[0];
      useAnalyse.getState().setChoix(ex.id, ex.versions.at(-1)!.id);
      useBanc.getState().set({ exemple: ex.id });

      // Liens directs pour préparer une démonstration :
      //   /?exemple=notes&run=v2.0-rc&ecran=4   lance l'analyse et affiche l'écran 4 à la fin
      //   /?banc=1                              lance le banc d'évaluation
      //   /?web=sauce-pb                        lance le test du site
      const q = new URLSearchParams(location.search);
      const a = useAnalyse.getState();
      const choisi = c.exemples.find((e) => e.id === q.get("exemple"));
      if (choisi) a.setChoix(choisi.id, choisi.versions.at(-1)!.id);
      if (q.get("ecran")) a.set({ ecranFinal: Number(q.get("ecran")) });
      const run = q.get("run"), exo = choisi || ex;
      if (run && exo.versions.some((v) => v.id === run)) { a.set({ version: run }); useApp.getState().aller("analyse"); a.lancer(); }
      if (q.has("banc")) { useApp.getState().aller("banc"); useBanc.getState().lancer(); }
      if (q.get("web") && PRESETS.some((p) => p.id === q.get("web"))) {
        useWeb.getState().choisirPreset(q.get("web")!); useApp.getState().aller("web"); useWeb.getState().lancer();
      }
    });
  }, []);

  return (
    <div className="flex min-h-full flex-col md:flex-row">
      <Sidebar />
      <main className="min-w-0 flex-1">
        <AnimatePresence mode="wait">
          <motion.div key={page} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
            className="mx-auto w-full max-w-[1340px] px-4 pt-7 pb-16 sm:px-8 md:px-11 md:pt-9">
            {page === "accueil" && <Accueil />}
            {page === "web" && <PageWeb />}
            {page === "analyse" && <PageCode />}
            {page === "projet" && <PageProjet />}
            {page === "banc" && <PageBanc />}
            {page === "journal" && <PageJournal />}
            {page === "rapport" && <PageRapport />}
          </motion.div>
        </AnimatePresence>
      </main>
      <Toaster position="top-right" theme={theme} richColors closeButton
        toastOptions={{ style: { fontFamily: "var(--font-sans)" } }} />
    </div>
  );
}
