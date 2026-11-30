import type { ReactNode } from "react";
import { BarChart3, Code2, FileText, FolderGit2, Globe, LayoutDashboard, Moon, ScrollText, Sun } from "lucide-react";
import { useApp, type Page } from "../store/app";
import { useAnalyse } from "../store/analyse";
import { useWeb } from "../store/web";
import { useBanc } from "../store/banc";
import { useProjet } from "../store/projet";
import { cn, Logo } from "./ui";

interface Item { page: Page; label: string; icone: ReactNode; actif?: boolean; badge?: ReactNode; off?: boolean }

export function Sidebar() {
  const { page, aller, journal, config, theme, basculerTheme } = useApp();
  const codeRun = useAnalyse((s) => s.running);
  const resume = useAnalyse((s) => s.resume);
  const origine = useAnalyse((s) => s.origine);
  const importRun = useProjet((s) => s.chargement);
  const webRun = useWeb((s) => s.running);
  const bancRun = useBanc((s) => s.running);

  const groupes: { titre?: string; items: Item[] }[] = [
    { items: [{ page: "accueil", label: "Accueil", icone: <LayoutDashboard /> }] },
    { titre: "Tester", items: [
      { page: "web", label: "Un site web", icone: <Globe />, actif: webRun },
      { page: "analyse", label: "Du code", icone: <Code2 />, actif: codeRun && origine === "code" },
      { page: "projet", label: "Un projet", icone: <FolderGit2 />, actif: (codeRun && origine === "projet") || importRun },
    ] },
    { titre: "Résultats", items: [
      { page: "banc", label: "Banc d'évaluation", icone: <BarChart3 />, actif: bancRun },
      { page: "journal", label: "Journal IA", icone: <ScrollText />,
        badge: <span className="ml-auto min-w-6 rounded-full bg-ink-2 px-2 text-center font-mono text-[11.5px] text-ink-fg-2">{journal.length}</span> },
      { page: "rapport", label: "Rapport", icone: <FileText />, off: !resume },
    ] },
  ];

  return (
    <aside className="no-print z-20 flex shrink-0 flex-col bg-ink text-ink-fg md:sticky md:top-0 md:h-screen md:w-[252px] md:px-3.5 md:py-5">
      <div className="flex items-center gap-3 px-4 py-3 md:px-2 md:pb-6 md:pt-0">
        <Logo className="size-9" />
        <div className="leading-tight">
          <div className="font-display text-[19px] font-bold tracking-[-0.02em] text-white">VeriTwin</div>
          <div className="text-xs text-ink-fg-2">Tests automatisés par IA</div>
        </div>
        <button onClick={basculerTheme} aria-label="Changer de thème"
          className="ml-auto grid size-9 place-items-center rounded-lg text-ink-fg-2 hover:bg-ink-2 hover:text-white md:hidden">
          {theme === "dark" ? <Sun className="size-[18px]" /> : <Moon className="size-[18px]" />}
        </button>
      </div>

      <nav className="scroll-thin flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:gap-0.5 md:overflow-visible md:px-0 md:pb-0">
        {groupes.map((g, i) => (
          <div key={i} className="contents md:block">
            {g.titre && <div className="hidden px-3 pt-4 pb-1.5 text-xs font-medium text-ink-fg-2/70 md:block">{g.titre}</div>}
            {g.items.map((it) => {
              const sel = page === it.page;
              return (
                <button key={it.page} onClick={() => !it.off && aller(it.page)} disabled={it.off}
                  title={it.off ? "Disponible après une vérification de code" : undefined}
                  className={cn(
                    "relative flex shrink-0 items-center gap-3 rounded-lg px-3 py-2 text-left font-medium whitespace-nowrap transition-colors md:w-full [&>svg]:size-[18px]",
                    sel ? "bg-ink-3 text-white" : "text-ink-fg-2 hover:bg-ink-2 hover:text-ink-fg",
                    it.off && "opacity-40 hover:bg-transparent",
                  )}>
                  {sel && <span aria-hidden className="absolute inset-y-1.5 left-0 hidden w-[6px] md:block">
                    <span className="absolute inset-y-0 left-0 w-[2px] rounded bg-accent-bright" />
                    <span className="absolute inset-y-0 left-1 w-[2px] rounded bg-accent-bright/45" />
                  </span>}
                  <span className={cn("[&>svg]:size-[18px]", sel && "text-accent-bright")}>{it.icone}</span>
                  {it.label}
                  {it.actif && <span className="relative ml-auto flex size-2.5" title="En cours">
                    <span className="absolute inline-flex size-full animate-ping rounded-full bg-accent-bright opacity-60" />
                    <span className="relative inline-flex size-2.5 rounded-full bg-accent-bright" />
                  </span>}
                  {!it.actif && it.badge}
                </button>
              );
            })}
          </div>
        ))}
      </nav>

      <div className="mt-auto hidden flex-col gap-2 md:flex">
        <div className="rounded-xl bg-ink-2 px-3.5 py-3 text-xs">
          <div className="flex items-center gap-2 font-semibold text-ink-fg">
            <span className={cn("size-2 rounded-full", !config ? "bg-neutral" : config.erreur ? "bg-ko" : config.mode === "demo" ? "bg-warn-mid" : "bg-ok-mid")} />
            {!config ? "Connexion…" : config.erreur ? "IA non configurée" : config.mode === "demo" ? "Mode démo" : `IA : ${config.mode}`}
          </div>
          {config && !config.erreur && <div className="mt-0.5 truncate text-ink-fg-2" title={config.modele}>{config.modele}</div>}
        </div>
        <button onClick={basculerTheme}
          className="flex items-center gap-3 rounded-lg px-3 py-2 text-left font-medium text-ink-fg-2 hover:bg-ink-2 hover:text-ink-fg">
          {theme === "dark" ? <Sun className="size-[18px]" /> : <Moon className="size-[18px]" />}
          {theme === "dark" ? "Thème clair" : "Thème sombre"}
        </button>
      </div>
    </aside>
  );
}
