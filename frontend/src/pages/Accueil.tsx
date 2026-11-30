import type { ReactNode } from "react";
import { motion } from "motion/react";
import { ArrowRight, BarChart3, CircleCheck, CircleX, Code2, FolderGit2, Globe, History, KeyRound, RotateCcw, Trash2 } from "lucide-react";
import { useApp, type EntreeHistorique } from "../store/app";
import { useAnalyse } from "../store/analyse";
import { useWeb } from "../store/web";
import { useBanc } from "../store/banc";
import { dateCourte } from "../lib/format";
import { Badge, Button, Card, CardTitle, cn, Vide } from "../components/ui";

/** Deux courbes superposées — le programme et son jumeau — qui se séparent là où se cache un bug. */
function IllustrationJumeaux() {
  const prog = "M0 70 C40 70 50 30 90 30 S140 70 180 70 S230 30 270 30 S300 50 310 62 C318 72 330 96 350 96 S380 60 410 60 S460 70 500 70";
  const jum = "M0 70 C40 70 50 30 90 30 S140 70 180 70 S230 30 270 30 S320 70 360 70 S410 30 450 30 S480 50 500 50";
  return (
    <svg viewBox="0 0 500 120" className="h-full w-full" preserveAspectRatio="none" aria-hidden>
      <path d={jum} pathLength={1} className="trace" fill="none" stroke="var(--accent-bright)" strokeOpacity=".55" strokeWidth="3" strokeLinecap="round" />
      <path d={prog} pathLength={1} className="trace [animation-delay:.15s]" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" />
      <motion.g initial={{ opacity: 0, scale: 0.5 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 1.5, type: "spring" }}
        style={{ transformOrigin: "330px 85px" }}>
        <circle cx="330" cy="85" r="13" fill="#ff6b7d" fillOpacity=".22" />
        <circle cx="330" cy="85" r="5.5" fill="#ff6b7d" />
      </motion.g>
    </svg>
  );
}

function Action({ icone, titre, texte, onClick, enCours }: { icone: ReactNode; titre: string; texte: string; onClick: () => void; enCours?: boolean }) {
  return (
    <button onClick={onClick}
      className="group flex flex-col items-start gap-3 rounded-2xl border border-line bg-surface p-5 text-left shadow-card transition-[border-color,box-shadow,transform] hover:-translate-y-0.5 hover:border-accent-line hover:shadow-lift">
      <div className="flex w-full items-center">
        <span className="grid size-11 place-items-center rounded-xl bg-accent-soft text-accent [&_svg]:size-[22px]">{icone}</span>
        {enCours && <Badge ton="accent" className="ml-auto">En cours</Badge>}
      </div>
      <div>
        <div className="font-display text-[18px] font-semibold tracking-[-0.01em]">{titre}</div>
        <p className="mt-1 text-[13.5px] text-fg-2">{texte}</p>
      </div>
      <span className="mt-auto inline-flex items-center gap-1.5 text-[13px] font-semibold text-accent">
        {enCours ? "Voir le suivi" : "Commencer"}<ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" />
      </span>
    </button>
  );
}

const ICONES = { web: <Globe />, code: <Code2 />, banc: <BarChart3 /> };

function LigneHistorique({ h }: { h: EntreeHistorique }) {
  const aller = useApp((s) => s.aller);
  const config = useApp((s) => s.config);
  const relancer = () => {
    const r = h.relance || {};
    if (h.type === "code" && r.exemple) {
      const a = useAnalyse.getState();
      a.setChoix(r.exemple, r.version);
      a.set({ vue: "choix" });
      aller("analyse");
    } else if (h.type === "web") {
      const w = useWeb.getState();
      if (r.preset) w.choisirPreset(r.preset);
      else w.set({ preset: null, url: r.url || "", identifiant: r.identifiant || "", motDePasse: "", consignes: r.consignes || "" });
      w.set({ vue: "form" });
      aller("web");
    } else if (h.type === "banc" && r.exemple) {
      useBanc.getState().set({ exemple: r.exemple });
      aller("banc");
    }
  };
  const relancable = h.type === "web" || (h.relance?.exemple && config?.exemples.some((e) => e.id === h.relance?.exemple));
  return (
    <li className="flex items-center gap-4 border-b border-line py-3 last:border-b-0">
      <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-surface-2 text-fg-2 [&_svg]:size-[18px]">{ICONES[h.type]}</span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-2">
          <span className="truncate font-semibold">{h.titre}</span>
          <span className="truncate text-[13px] text-fg-3">{h.detail}</span>
        </div>
        <div className={cn("flex items-center gap-1.5 text-[13px]", h.statut === "ko" ? "text-ko" : h.statut === "ok" ? "text-ok" : "text-fg-2")}>
          {h.statut === "ko" ? <CircleX className="size-3.5" /> : <CircleCheck className="size-3.5" />}{h.resultat}
        </div>
      </div>
      <span className="hidden text-[13px] whitespace-nowrap text-fg-3 sm:block">{dateCourte(h.date)}</span>
      {relancable && <Button size="sm" variant="ghost" onClick={relancer} title="Préparer la même vérification"><RotateCcw />Refaire</Button>}
    </li>
  );
}

export function Accueil() {
  const { aller, config, erreurConfig, historique, effacerHistorique } = useApp();
  const webRun = useWeb((s) => s.running);
  const codeRun = useAnalyse((s) => s.running);
  const bancRun = useBanc((s) => s.running);

  return (
    <>
      <section className="relative mb-6 overflow-hidden rounded-3xl bg-ink dark:border dark:border-line dark:bg-surface px-6 pt-8 pb-0 text-ink-fg sm:px-9 sm:pt-10">
        <div className="relative z-10 max-w-[560px]">
          <h1 className="font-display text-[34px] leading-[1.08] font-bold tracking-[-0.03em] text-white sm:text-[44px]">
            Un jumeau écrit par l'IA pour trouver les bugs de votre programme.
          </h1>
          <p className="mt-4 max-w-[52ch] text-[15px] text-ink-fg-2">
            VeriTwin réécrit votre application à partir du cahier des charges, exécute les deux versions sur les mêmes entrées
            et signale chaque endroit où elles ne sont pas d'accord.
          </p>
        </div>
        <div className="relative -mx-6 mt-4 h-[110px] sm:-mx-9 sm:h-[130px]"><IllustrationJumeaux /></div>
      </section>

      {(erreurConfig || config?.erreur) && (
        <Card className="mb-6 flex items-start gap-4 border-warn-line bg-warn-soft">
          <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-warn-mid/20 text-warn"><KeyRound className="size-5" /></span>
          <div className="text-fg-2">
            <div className="font-semibold text-fg">{erreurConfig ? "Le serveur ne répond pas" : "L'IA n'est pas configurée"}</div>
            {erreurConfig ? <p>Lancez <code className="font-mono text-fg">python app.py</code>, puis rechargez cette page.</p> : (
              <p>{config!.erreur}. Ajoutez votre clé dans <code className="font-mono text-fg">GEMINI_API_KEY=</code> du fichier <code className="font-mono text-fg">.env</code> (clé gratuite sur aistudio.google.com),
                ou écrivez <code className="font-mono text-fg">VERITWIN_FOURNISSEUR=demo</code> pour essayer sans IA. Relancez ensuite le serveur.</p>
            )}
          </div>
        </Card>
      )}

      <div className="mb-8 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Action icone={<Globe />} titre="Tester un site web" enCours={webRun} onClick={() => aller("web")}
          texte="Un agent ouvre le site dans Chrome, le parcourt comme un utilisateur et rapporte les bugs avec captures." />
        <Action icone={<Code2 />} titre="Tester du code" enCours={codeRun} onClick={() => aller("analyse")}
          texte="Une fonction Python et son cahier des charges : l'IA conçoit les tests, juge les écarts et propose une correction." />
        <Action icone={<FolderGit2 />} titre="Tester un projet" onClick={() => aller("projet")}
          texte="Un dépôt GitHub, une archive .zip ou un dossier : choisissez une fonction, VeriTwin la teste dans son projet." />
        <Action icone={<BarChart3 />} titre="Banc d'évaluation" enCours={bancRun} onClick={() => aller("banc")}
          texte="Mesurez VeriTwin sur des versions où des bugs ont été cachés exprès, et comparez les techniques de test." />
      </div>

      <Card className="p-0">
        <div className="flex items-center gap-2 px-5 pt-4 pb-1">
          <CardTitle className="mb-0">Dernières vérifications</CardTitle>
          {historique.length > 0 && <Button size="sm" variant="ghost" className="ml-auto" onClick={effacerHistorique}><Trash2 />Effacer</Button>}
        </div>
        {historique.length ? (
          <ul className="px-5 pb-2">{historique.slice(0, 8).map((h) => <LigneHistorique key={h.id} h={h} />)}</ul>
        ) : (
          <Vide icone={<History />} titre="Aucune vérification pour l'instant"
            texte="Vos tests apparaîtront ici, avec leur résultat, pour les refaire en un clic."
            action={<Button variant="primary" onClick={() => aller("analyse")}>Essayer sur un exemple</Button>} />
        )}
      </Card>
    </>
  );
}
