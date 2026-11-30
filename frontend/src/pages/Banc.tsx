import { Check, Minus, Play, RotateCcw } from "lucide-react";
import { motion } from "motion/react";
import { useApp } from "../store/app";
import { useBanc } from "../store/banc";
import { COURT } from "../lib/format";
import { Alert, Barres, Button, Card, CardTitle, cn, PageHeader, Select, Spinner, Tuile, Vide } from "../components/ui";
import { BarChart3 } from "lucide-react";

const Marque = ({ oui }: { oui: boolean }) => oui
  ? <span className="inline-grid size-5 place-items-center rounded-full bg-ok text-white" title="oui"><Check className="size-3 stroke-[3]" /></span>
  : <Minus className="inline size-4 text-line-strong" aria-label="non" />;

export function PageBanc() {
  const config = useApp((s) => s.config);
  const b = useBanc();
  const bug = b.lignes.filter((l) => l.bugs.length), ref = b.lignes.filter((l) => !l.bugs.length);
  const n = bug.length;
  const compte = (f: (l: (typeof bug)[number]) => boolean) => bug.filter(f).length;
  const fp = ref.filter((l) => l.veritwin_detecte).length;

  return (
    <>
      <PageHeader titre="Banc d'évaluation"
        sousTitre="Toutes les versions d'un programme d'exemple, dont certaines contiennent des bugs cachés, sont analysées avec les mêmes cas de test et le même jumeau. On compare les tests écrits à la main, VeriTwin et chaque technique de conception."
        actions={<>
          <Select className="min-w-[200px]" value={b.exemple} disabled={b.running} onChange={(e) => b.set({ exemple: e.target.value })} aria-label="Programme d'exemple">
            {config?.exemples.map((e) => <option key={e.id} value={e.id}>{e.nom}</option>)}
          </Select>
          <Button variant="primary" onClick={b.lancer} disabled={b.running || !config}>
            {b.running ? <><Spinner className="size-4 border-white/40 border-t-white" />Banc en cours</> : b.fini ? <><RotateCcw />Relancer le banc</> : <><Play className="fill-current" />Lancer le banc</>}
          </Button>
        </>} />

      {b.erreur && <Alert>{b.erreur}</Alert>}

      {!b.versions.length && !b.running ? (
        <Card><Vide icone={<BarChart3 />} titre="Aucun banc lancé" texte="Choisissez un programme d'exemple et lancez le banc pour mesurer VeriTwin version par version." /></Card>
      ) : (
        <>
          <Card className="mb-4">
            <div className="mb-2 flex items-center gap-3.5">
              <div className="h-2 flex-1 overflow-hidden rounded-full bg-surface-3">
                <motion.div className="h-full rounded-full bg-accent" animate={{ width: `${b.versions.length ? (100 * b.lignes.length) / b.versions.length : 0}%` }} />
              </div>
              <span className="font-mono text-[12.5px]">{b.lignes.length} / {b.versions.length}</span>
            </div>
            <div className="flex items-center gap-2 text-[13px] text-fg-3">{b.running && <Spinner className="size-3.5" />}{b.statut}</div>
          </Card>

          {b.fini && (
            <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="mb-4 grid gap-3 md:grid-cols-3">
              <Tuile accent label="VeriTwin" valeur={`${compte((l) => l.veritwin_detecte)} / ${n}`} sous="versions boguées détectées" />
              <Tuile label="Corrections validées" valeur={`${compte((l) => l.corrige)} / ${n}`} sous="conformes à la référence" />
              <Tuile label="Fausses alertes" valeur={<span className={fp ? "text-ko" : "text-ok"}>{fp}</span>} sous="sur la version correcte" />
            </motion.div>
          )}

          <Card className="mb-4 overflow-hidden p-0">
            <div className="scroll-thin overflow-auto">
              <table className="w-full text-[13.5px]">
                <thead className="bg-surface-2 text-fg-2">
                  <tr>
                    <th className="px-3 py-2.5 text-left font-semibold">Version</th>
                    <th className="px-3 py-2.5 text-left font-semibold">Bugs injectés</th>
                    <th className="px-3 py-2.5 text-center font-semibold text-accent">VeriTwin</th>
                    <th className="px-3 py-2.5 text-center font-semibold">Corrigé</th>
                    {b.techniques.map((t) => <th key={t.id} title={t.nom} className="px-3 py-2.5 text-center font-semibold">{COURT[t.id] || t.nom}</th>)}
                    <th className="px-3 py-2.5 text-right font-semibold">Durée</th>
                  </tr>
                </thead>
                <tbody>
                  {b.versions.map((v) => {
                    const l = b.lignes.find((x) => x.id === v.id);
                    const enCours = b.enCours === v.id && !l;
                    return (
                      <tr key={v.id} className={cn("border-t border-line", enCours && "bg-accent-soft")}>
                        <td className="px-3 py-2.5"><div className="font-semibold whitespace-nowrap">{v.id}</div>
                          <div className="text-xs whitespace-nowrap text-fg-3">{v.nom.split(" — ")[1] || ""}</div></td>
                        {!l ? <>
                          <td className="px-3 py-2.5 text-fg-3">{enCours ? <span className="flex items-center gap-2"><Spinner className="size-3.5" />Analyse en cours</span> : "En attente"}</td>
                          <td colSpan={3 + b.techniques.length} />
                        </> : <>
                          <td className="px-3 py-2.5">{l.bugs.length ? l.bugs.map((x) => (
                            <span key={x.id} title={x.titre} className="mr-1 mb-0.5 inline-block rounded border border-line bg-surface-2 px-1.5 text-[11.5px] whitespace-nowrap text-fg-2">{x.id} {x.regle}</span>))
                            : <span className="text-fg-3">aucun</span>}</td>
                          <td className="px-3 py-2.5 text-center"><Marque oui={l.veritwin_detecte} /></td>
                          <td className="px-3 py-2.5 text-center">{l.bugs.length ? <Marque oui={l.corrige} /> : <span className="text-fg-3">–</span>}</td>
                          {b.techniques.map((t) => <td key={t.id} className="px-3 py-2.5 text-center"><Marque oui={l.techniques[t.id]} /></td>)}
                          <td className="px-3 py-2.5 text-right font-mono text-[12.5px] whitespace-nowrap">{String(l.duree).replace(".", ",")} s</td>
                        </>}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>

          {b.fini && (
            <Card>
              <CardTitle>Versions boguées détectées, par méthode</CardTitle>
              <Barres lignes={[
                { nom: "VeriTwin (toutes techniques)", v: compte((l) => l.veritwin_detecte), max: n, texte: `${compte((l) => l.veritwin_detecte)} / ${n}` },
                ...b.techniques.map((t) => { const v = compte((l) => l.techniques[t.id]); return { nom: t.nom, v, max: n, gris: !t.ia, texte: `${v} / ${n}` }; }),
              ]} />
            </Card>
          )}
        </>
      )}
    </>
  );
}
