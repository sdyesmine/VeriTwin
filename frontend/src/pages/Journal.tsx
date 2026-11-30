import { useMemo, useState } from "react";
import { ChevronRight, ScrollText, Search } from "lucide-react";
import { useApp } from "../store/app";
import { ROLES, TACHES } from "../lib/format";
import type { EntreeJournal } from "../lib/types";
import { Badge, Button, Card, CardTitle, cn, Input, PageHeader, Vide } from "../components/ui";

const SOURCES: Record<string, ["ok" | "accent" | "warn", string]> = { live: ["ok", "En direct"], cache: ["accent", "Cache"], "démo": ["warn", "Démo"] };

function Appel({ j }: { j: EntreeJournal }) {
  const [ouvert, setOuvert] = useState(false);
  const [ton, lbl] = SOURCES[j.source] || ["accent", j.source];
  return (
    <div className="mb-2 overflow-hidden rounded-xl border border-line bg-surface shadow-card">
      <button onClick={() => setOuvert(!ouvert)} aria-expanded={ouvert}
        className="grid w-full grid-cols-[18px_36px_1fr_auto] items-center gap-3 px-4 py-3 text-left hover:bg-surface-2 md:grid-cols-[18px_36px_100px_1fr_auto_auto_60px]">
        <ChevronRight className={cn("size-4 text-fg-3 transition-transform", ouvert && "rotate-90")} />
        <span className="font-mono text-xs text-fg-3">#{j.n}</span>
        <span className="hidden font-semibold md:block">{ROLES[j.role] || j.role}</span>
        <span className="truncate"><span className="font-semibold md:hidden">{ROLES[j.role] || j.role} : </span>{j.etape}</span>
        <span className="hidden truncate font-mono text-xs text-fg-3 md:block">{j.fournisseur} / {j.modele}</span>
        <Badge ton={ton}>{lbl}</Badge>
        <span className="hidden text-right font-mono text-xs text-fg-3 md:block">{String(j.duree).replace(".", ",")} s</span>
      </button>
      {ouvert && (
        <div className="grid border-t border-line lg:grid-cols-2">
          {[["Consigne envoyée", j.prompt], ["Réponse reçue", j.reponse]].map(([t, x], i) => (
            <div key={t} className={cn("min-w-0", i && "border-t border-line lg:border-t-0 lg:border-l")}>
              <h4 className="border-b border-line bg-surface-2 px-4 py-2 text-xs font-semibold text-fg-2">{t}</h4>
              <pre className="scroll-thin m-0 max-h-[460px] overflow-auto bg-code px-4 py-3 font-mono text-xs break-words whitespace-pre-wrap text-code-fg">{x}</pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function PageJournal() {
  const { journal, roles, aller } = useApp();
  const [filtre, setFiltre] = useState("");
  const [role, setRole] = useState<string | null>(null);
  const liste = useMemo(() => {
    const f = filtre.toLowerCase();
    return journal.filter((j) => (!role || j.role === role) &&
      (!f || `${j.etape} ${j.prompt} ${j.reponse}`.toLowerCase().includes(f)));
  }, [journal, filtre, role]);

  return (
    <>
      <PageHeader titre="Journal IA"
        sousTitre="Chaque question posée à l'IA et sa réponse exacte. Rien n'est caché : c'est ce qui rend le raisonnement explicable." />
      <Card className="mb-5 overflow-hidden p-0">
        <CardTitle className="px-5 pt-4">Modèle utilisé par rôle</CardTitle>
        <div className="scroll-thin overflow-auto">
          <table className="w-full text-[13.5px]">
            <thead className="bg-surface-2 text-left text-fg-2"><tr>
              <th className="px-5 py-2 font-semibold">Rôle</th><th className="px-3 py-2 font-semibold">Fournisseur et modèle</th><th className="px-3 py-2 font-semibold">Tâche</th></tr></thead>
            <tbody>{Object.entries(roles).map(([r, d]) => (
              <tr key={r} className="border-t border-line"><td className="px-5 py-2.5 font-semibold">{ROLES[r] || r}</td>
                <td className="px-3 py-2.5 font-mono text-[12.5px]">{d}</td><td className="px-3 py-2.5 text-fg-3">{TACHES[r] || ""}</td></tr>))}
            </tbody>
          </table>
        </div>
      </Card>

      {journal.length ? (
        <>
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <div className="relative min-w-[220px] flex-1 sm:max-w-sm">
              <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-3" />
              <Input className="h-10 pl-9" placeholder="Rechercher dans les consignes et réponses" value={filtre} onChange={(e) => setFiltre(e.target.value)} />
            </div>
            {[null, ...Object.keys(ROLES)].map((r) => (
              <Button key={r ?? "tous"} size="sm" variant={role === r ? "primary" : "ghost"} onClick={() => setRole(r)}>{r ? ROLES[r] : "Tous"}</Button>
            ))}
            <span className="ml-auto text-[13px] text-fg-3">{liste.length} sur {journal.length}</span>
          </div>
          {liste.map((j) => <Appel key={j.n} j={j} />)}
        </>
      ) : (
        <Card><Vide icone={<ScrollText />} titre="Aucun appel pour l'instant" texte="Le journal se remplit pendant une vérification."
          action={<Button onClick={() => aller("analyse")}>Lancer une vérification</Button>} /></Card>
      )}
    </>
  );
}
