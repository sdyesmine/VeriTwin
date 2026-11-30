import { useEffect, useMemo, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { ArrowRight, Check, ChevronLeft, ChevronRight, FileText, Play, Plus, X } from "lucide-react";
import { useApp } from "../store/app";
import { useAnalyse, type Etape } from "../store/analyse";
import { COUPABLE, COURT, entreesTexte, markdown, NOMS_LANGAGES, plural, sec } from "../lib/format";
import type { Desaccord } from "../lib/types";
import {
  Alert, Badge, Barres, BlocCode, Button, Callout, Card, CardTitle, cn, Compteur, Depliable, Field, PageHeader,
  Select, Spinner, Textarea, tonGravite, Tuile,
} from "../components/ui";

/* ====================================================================== Choix du programme */
function Choix() {
  const config = useApp((s) => s.config);
  const a = useAnalyse();
  const ex = config?.exemples.find((e) => e.id === a.choix);
  const version = ex?.versions.find((v) => v.id === a.version);

  return (
    <>
      <PageHeader titre="Tester du code" sousTitre="Choisissez le programme à vérifier, ou collez le vôtre." />
      <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {config?.exemples.map((e) => (
          <button key={e.id} onClick={() => a.setChoix(e.id, e.versions.at(-1)!.id)}
            className={cn("flex flex-col gap-1 rounded-2xl border bg-surface p-4.5 text-left shadow-card transition-[border-color,box-shadow]",
              a.choix === e.id ? "border-accent shadow-[0_0_0_1px_var(--accent)_inset,0_0_0_4px_var(--accent-soft)]" : "border-line hover:border-line-strong")}>
            <span className="flex items-center font-display text-[17px] font-semibold">{e.nom}{a.choix === e.id && <Check className="ml-auto size-4 text-accent" />}</span>
            <span className="text-[13px] text-fg-2">{e.domaine}</span>
          </button>
        ))}
        <button onClick={() => a.setChoix("perso")}
          className={cn("flex flex-col gap-1 rounded-2xl border border-dashed p-4.5 text-left transition-[border-color,background]",
            a.choix === "perso" ? "border-solid border-accent bg-surface shadow-[0_0_0_1px_var(--accent)_inset,0_0_0_4px_var(--accent-soft)]" : "border-line-strong hover:bg-surface")}>
          <span className="flex items-center gap-2 font-display text-[17px] font-semibold"><Plus className="size-4 text-accent" />Mon propre code</span>
          <span className="text-[13px] text-fg-2">N'importe quelle fonction Python</span>
        </button>
      </div>

      <AnimatePresence mode="wait">
        <motion.div key={a.choix} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }}>
          {ex ? (
            <Card className="grid gap-8 p-6 lg:grid-cols-[1fr_1.2fr]">
              <div>
                <h3 className="text-[24px] font-bold tracking-[-0.02em]">{ex.nom}</h3>
                <p className="text-fg-2">{ex.domaine}</p>
                <div className="mt-4 mb-6 inline-block rounded-lg bg-code px-3.5 py-2 font-mono text-[12.5px] text-accent-bright">{ex.signature}</div>
                <Field label="Version à vérifier" htmlFor="version" hint={version?.desc}>
                  <Select id="version" value={a.version} onChange={(e) => a.set({ version: e.target.value })}>
                    {ex.versions.map((v) => <option key={v.id} value={v.id}>{v.nom}</option>)}
                  </Select>
                </Field>
              </div>
              <div>
                <div className="mb-2 flex items-center gap-2 text-[13px] font-semibold text-fg-2"><FileText className="size-4" />Cahier des charges</div>
                <div className="prose-vt scroll-thin max-h-[340px] overflow-auto rounded-xl border border-line bg-surface-2 px-5 py-3 text-[13.5px]"
                  dangerouslySetInnerHTML={{ __html: markdown(ex.spec) }} />
              </div>
            </Card>
          ) : (
            <Card className="grid gap-5 p-6 lg:grid-cols-2">
              <Field label="Cahier des charges" htmlFor="perso-spec" hint="Décrivez les règles à respecter, une par ligne si possible.">
                <Textarea id="perso-spec" rows={14} spellCheck={false} value={a.persoSpec} onChange={(e) => a.set({ persoSpec: e.target.value })}
                  placeholder={"Exemple :\nFonction remise(prix, fidele)\nR1. Si prix est négatif, lever ValueError.\nR2. 20 % de remise si le prix est supérieur ou égal à 50 euros.\n..."} />
              </Field>
              <Field label="Fonction Python" htmlFor="perso-code">
                <Textarea id="perso-code" code rows={14} spellCheck={false} value={a.persoCode} onChange={(e) => a.set({ persoCode: e.target.value })}
                  placeholder={"def remise(prix, fidele):\n    ..."} />
              </Field>
            </Card>
          )}
        </motion.div>
      </AnimatePresence>

      <div className="mt-5">
        {a.erreurChoix && <Alert>{a.erreurChoix}</Alert>}
        <Button variant="primary" size="lg" onClick={a.lancer} disabled={!config}><Play className="fill-current" />Lancer la vérification</Button>
      </div>
    </>
  );
}

/* ====================================================================== Frise des étapes */
const NOMS = ["Préparer les tests", "Écrire le jumeau", "Comparer", "Juger", "Réparer", "Résultat"];
const texteEtape = (e: Etape) =>
  ({ attente: "En attente", encours: "En cours", fait: e.duree != null ? `Terminé, ${sec(e.duree)}` : "Terminé", saute: "Non nécessaire", interrompu: "Interrompu" })[e.statut];

function Frise() {
  const { etapes, ecran, pret, allerA } = useAnalyse();
  return (
    <ol className="mb-7 grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-6">
      {NOMS.map((nom, i) => {
        const n = i + 1, e = etapes[n], vue = ecran === n, ok = pret.includes(n);
        const rempli = e.statut === "fait" || e.statut === "encours";
        return (
          <li key={n}>
            <button onClick={() => ok && allerA(n)} disabled={!ok}
              className={cn("relative flex w-full items-center gap-2.5 overflow-hidden rounded-xl border bg-surface px-3 pt-3 pb-3.5 text-left transition-colors disabled:cursor-default",
                vue ? "border-accent bg-accent-soft" : "border-line", ok && !vue && "hover:border-line-strong")}>
              <span className={cn("grid size-7 shrink-0 place-items-center rounded-full border-[1.5px] font-display text-[13px] font-bold",
                e.statut === "fait" ? "border-accent bg-accent text-white" : e.statut === "encours" ? "animate-spin border-accent border-t-transparent text-transparent"
                  : e.statut === "saute" ? "border-dashed border-line-strong text-fg-3" : e.statut === "interrompu" ? "border-ko text-ko" : "border-line-strong text-fg-3")}>
                {e.statut === "fait" ? <Check className="size-3.5 stroke-[3]" /> : e.statut === "interrompu" ? <X className="size-3.5" /> : n}
              </span>
              <span className="flex min-w-0 flex-col leading-tight">
                <b className="truncate text-[13px] font-semibold">{nom}</b>
                <small className={cn("text-[11.5px]", e.statut === "encours" ? "font-semibold text-accent" : e.statut === "interrompu" ? "text-ko" : "text-fg-3")}>{texteEtape(e)}</small>
              </span>
              <span className={cn("absolute bottom-[5px] left-0 h-[2px] bg-accent transition-[width] duration-500", rempli ? "w-full" : "w-0")} />
              <span className={cn("absolute bottom-px left-0 h-[2px] bg-accent-bright transition-[width] delay-100 duration-500", rempli ? "w-full" : "w-0")} />
            </button>
          </li>
        );
      })}
    </ol>
  );
}

/* ====================================================================== Écrans */
function Ecran({ titre, explication, attente, pret, children }: { titre: string; explication?: string; attente: string; pret: boolean; children: ReactNode }) {
  return (
    <section>
      <h2 className="mb-3 text-[28px] font-bold tracking-[-0.025em]">{titre}</h2>
      {explication && <p className="twin-rule mb-7 max-w-[760px] rounded-r-xl border border-l-0 border-line bg-surface py-3 pr-4 pl-6 text-[15.5px] leading-relaxed text-fg-2">{explication}</p>}
      {pret ? children : <div className="flex items-center gap-3 py-10 text-[15px] text-fg-2"><Spinner />{attente}</div>}
    </section>
  );
}

function Ecran1() {
  const e1 = useAnalyse((s) => s.e1)!;
  const vf = (v: unknown) => (v === true || v === "true" ? "V" : v === false || v === "false" ? "F" : v == null ? "–" : String(v));
  return (
    <>
      <div className="mb-6 flex items-baseline gap-3">
        <span className="font-display text-[64px] leading-none font-bold tracking-[-0.04em] text-accent"><Compteur valeur={e1.total} /></span>
        <span className="text-[16px] text-fg-2">tests préparés</span>
      </div>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
        {e1.techniques.map((t) => (
          <div key={t.id} className={cn("flex flex-col gap-1 rounded-xl border p-4", t.ia ? "border-line bg-surface shadow-card" : "border-dashed border-line-strong")}>
            <span className="font-display text-[32px] leading-none font-bold">{t.nb_cas}</span>
            <span className="font-semibold">{t.nom}</span>
            {!t.ia && <span className="text-xs text-fg-3">Tirés au hasard, pour comparer</span>}
          </div>
        ))}
      </div>
      <Depliable titre={`Ambiguïtés du cahier des charges (${e1.ambiguites.length})${e1.table ? " et table de décision" : ""}`}>
        <ul className="flex flex-col">
          {(e1.ambiguites.length ? e1.ambiguites : ["Aucune ambiguïté relevée."]).map((x, i) => (
            <li key={i} className="relative border-b border-line py-2.5 pl-4 text-fg-2 last:border-b-0 before:absolute before:top-[18px] before:left-0 before:size-1.5 before:rounded-full before:bg-accent-line">{x}</li>
          ))}
        </ul>
        {e1.table && (
          <div className="scroll-thin mt-4 overflow-auto rounded-xl border border-line">
            <table className="w-full text-[13px]">
              <thead><tr className="bg-surface-2 text-left text-fg-2"><th className="px-3 py-2 font-semibold">Condition</th>
                {e1.table.colonnes.map((_, i) => <th key={i} className="px-3 py-2 text-center font-semibold">R{i + 1}</th>)}</tr></thead>
              <tbody>
                {e1.table.conditions.map((c, ci) => (
                  <tr key={ci} className="border-t border-line"><td className="px-3 py-2">{c}</td>
                    {e1.table!.colonnes.map((col, k) => <td key={k} className="px-3 py-2 text-center font-mono">{vf((col.valeurs || [])[ci])}</td>)}</tr>
                ))}
                <tr className="border-t border-line"><td className="px-3 py-2 font-semibold">Résultat</td>
                  {e1.table.colonnes.map((col, k) => <td key={k} className="px-3 py-2 text-center text-xs">{col.action}</td>)}</tr>
              </tbody>
            </table>
          </div>
        )}
      </Depliable>
    </>
  );
}

function Ecran2() {
  const { e2, source, sujet } = useAnalyse();
  const autre = sujet?.langage && sujet.langage !== "python" ? NOMS_LANGAGES[sujet.langage] || sujet.langage : null;
  const lignes = (c: string) => c.trim().split("\n").length;
  return (
    <>
      <div className="grid items-center gap-3 md:grid-cols-[1fr_90px_1fr]">
        <div className="rounded-2xl border border-line bg-surface p-7 shadow-card">
          <div className="font-display text-[24px] font-bold tracking-[-0.02em]">Programme</div>
          <div className="mt-1.5 text-fg-2">{lignes(source)} lignes, écrit par le développeur{autre && ` en ${autre}`}</div>
        </div>
        <div className="relative py-3 text-center font-display font-semibold text-fg-3">
          <span className="absolute top-[calc(50%-16px)] right-3.5 left-3.5 hidden h-[2px] bg-line-strong md:block" />
          face à
          <span className="absolute top-[calc(50%+14px)] right-3.5 left-3.5 hidden h-[2px] bg-accent-line md:block" />
        </div>
        <div className="rounded-2xl border border-ink bg-ink p-7 text-ink-fg shadow-card dark:border-accent-line">
          <div className="font-display text-[24px] font-bold tracking-[-0.02em] text-white">Jumeau</div>
          <div className="mt-1.5 text-ink-fg-2">{lignes(e2!.code)} lignes, écrit par l'IA{autre && " en Python"}</div>
        </div>
      </div>
      <Depliable titre="Choix de l'IA et code des deux versions">
        {e2!.choix.length > 0 && (
          <ul className="mb-4">{e2!.choix.map((c, i) => (
            <li key={i} className="relative border-b border-line py-2.5 pl-4 text-fg-2 last:border-b-0 before:absolute before:top-[18px] before:left-0 before:size-1.5 before:rounded-full before:bg-accent-line">{c}</li>))}
          </ul>
        )}
        <div className="grid gap-4 xl:grid-cols-2">
          <BlocCode titre="Programme du développeur" code={source} />
          <BlocCode titre="Jumeau (IA)" code={e2!.code} />
        </div>
      </Depliable>
    </>
  );
}

function CarteDesaccord({ d }: { d: Desaccord }) {
  return (
    <div className="mb-2.5 rounded-xl border border-l-[3px] border-line border-l-ko bg-surface px-4 py-3 shadow-card">
      <div className="mb-2 font-mono text-[12.5px] text-fg-2">{entreesTexte(d.entrees)}</div>
      <div className="grid grid-cols-2 gap-3">
        <div><div className="text-xs font-semibold text-fg-3">Programme</div><div className="font-mono text-[13px] break-words text-ko">{d.programme}</div></div>
        <div><div className="text-xs font-semibold text-fg-3">Jumeau</div><div className="font-mono text-[13px] break-words text-ok">{d.jumeau}</div></div>
      </div>
    </div>
  );
}

/** Des désaccords de natures différentes : d'abord deux résultats chiffrés qui diffèrent, puis un côté en erreur. */
function exemplesVaries(liste: Desaccord[], n = 2) {
  const nature = (d: Desaccord) => (/Error/.test(d.programme) ? 2 : 0) + (/Error/.test(d.jumeau) ? 1 : 0);
  const groupes = [0, 1, 2, 3].map((k) => liste.filter((d) => nature(d) === k)).filter((g) => g.length);
  const choix: Desaccord[] = [], techniques = new Set<string>();
  while (choix.length < n && groupes.some((g) => g.length)) {
    for (const g of groupes) {
      if (choix.length >= n || !g.length) continue;
      const i = Math.max(0, g.findIndex((d) => !techniques.has(d.techniques[0])));
      const [d] = g.splice(i, 1);
      techniques.add(d.techniques[0]);
      choix.push(d);
    }
  }
  return choix;
}

const CIRC = 2 * Math.PI * 50;
function Ecran3() {
  const { cas, resultats, vus, desaccords, comparaisonFinie } = useAnalyse();
  const ko = desaccords.length, ok = vus - ko, total = Math.max(1, cas.length);
  const lOk = (CIRC * ok) / total, lKo = (CIRC * ko) / total;
  const exemples = useMemo(() => (comparaisonFinie ? exemplesVaries([...desaccords]) : desaccords.slice(0, 2)), [comparaisonFinie, desaccords]);
  return (
    <>
      <div className="grid items-start gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
        <Card className="flex flex-col items-center p-6 text-center">
          <svg viewBox="0 0 120 120" className="size-44" aria-label={`${ok} cas d'accord, ${ko} désaccords`}>
            <circle cx="60" cy="60" r="50" fill="none" strokeWidth="10" stroke="var(--surface-3)" />
            <circle cx="60" cy="60" r="50" fill="none" strokeWidth="10" stroke="var(--ok-mid)" strokeDasharray={`${lOk} ${CIRC}`} transform="rotate(-90 60 60)" className="transition-all duration-300" />
            <circle cx="60" cy="60" r="50" fill="none" strokeWidth="10" stroke="var(--ko)" strokeDasharray={`${lKo} ${CIRC}`} strokeDashoffset={-lOk} transform="rotate(-90 60 60)" className="transition-all duration-300" />
            <text x="60" y="64" textAnchor="middle" className="fill-fg font-display text-[26px] font-bold">{vus}</text>
            <text x="60" y="77" textAnchor="middle" className="fill-fg-3 text-[7.5px]">cas comparés</text>
          </svg>
          <div className="mt-3 flex gap-6 text-[12.5px] text-fg-3">
            <div><b className="block font-display text-[20px] text-ok tabular-nums">{ok}</b>d'accord</div>
            <div><b className="block font-display text-[20px] text-ko tabular-nums">{ko}</b>désaccords</div>
          </div>
        </Card>
        <div>
          {exemples.map((d) => <CarteDesaccord key={d.id} d={d} />)}
          {comparaisonFinie && !ko && <Callout>Aucun désaccord : le programme et son jumeau répondent pareil partout.</Callout>}
          {!comparaisonFinie && !ko && <div className="flex items-center gap-3 py-6 text-fg-2"><Spinner />Exécution des cas de test…</div>}
        </div>
      </div>
      <Depliable titre={`Tous les cas (${cas.length}) et tous les désaccords (${ko})`}>
        <div className="mb-3.5 flex items-center gap-3.5">
          <div className="h-2 flex-1 overflow-hidden rounded-full bg-surface-3">
            <div className="h-full rounded-full bg-accent transition-[width]" style={{ width: `${(100 * vus) / total}%` }} />
          </div>
          <span className="font-mono text-[12.5px]">{vus} / {cas.length}</span>
        </div>
        <div className="flex flex-wrap gap-[3px]">
          {cas.map((c) => (
            <i key={c.id} title={`Cas ${c.id} : ${entreesTexte(c.entrees)}`}
              className={cn("inline-block size-3 rounded-[3px] border transition-transform hover:scale-150",
                resultats[c.id] === undefined ? "border-line bg-surface-3" : resultats[c.id] ? "border-ok-mid bg-ok-mid" : "border-ko bg-ko")} />
          ))}
        </div>
        <div className="mt-3.5 flex flex-wrap gap-4 text-[12.5px] text-fg-3">
          <span className="flex items-center gap-1.5"><i className="size-3 rounded-[3px] bg-ok-mid" />Résultats identiques</span>
          <span className="flex items-center gap-1.5"><i className="size-3 rounded-[3px] bg-ko" />Désaccord</span>
          <span className="flex items-center gap-1.5"><i className="size-3 rounded-[3px] border border-line bg-surface-3" />En attente</span>
        </div>
        {ko > 0 && (
          <div className="scroll-thin mt-5 max-h-[380px] overflow-auto rounded-xl border border-line">
            <table className="w-full text-[13px]">
              <thead className="sticky top-0 bg-surface-2 text-left text-fg-2"><tr>
                <th className="px-3 py-2 text-right font-semibold">Cas</th><th className="px-3 py-2 font-semibold">Entrées</th>
                <th className="px-3 py-2 font-semibold">Programme</th><th className="px-3 py-2 font-semibold">Jumeau</th><th className="px-3 py-2 font-semibold">Technique</th></tr></thead>
              <tbody>{desaccords.map((d) => (
                <tr key={d.id} className="border-t border-line align-top">
                  <td className="px-3 py-2 text-right font-mono text-fg-3">{d.id}</td>
                  <td className="px-3 py-2 font-mono text-[12.5px]">{entreesTexte(d.entrees)}</td>
                  <td className="px-3 py-2 font-mono text-[12.5px] text-ko">{d.programme}</td>
                  <td className="px-3 py-2 font-mono text-[12.5px] text-ok">{d.jumeau}</td>
                  <td className="px-3 py-2">{d.techniques.map((t) => <span key={t} className="mr-1 inline-block rounded border border-line bg-surface-2 px-1.5 text-[11.5px] text-fg-2">{COURT[t] || t}</span>)}</td>
                </tr>))}
              </tbody>
            </table>
          </div>
        )}
      </Depliable>
    </>
  );
}

function Ecran4() {
  const { e4, e4Vide } = useAnalyse();
  if (e4Vide) return <Callout>{e4Vide}</Callout>;
  const prog = e4!.defauts.filter((d) => d.coupable === "programme").length;
  const rail = (d: { coupable: string; gravite: string }) =>
    d.coupable !== "programme" ? "bg-accent-line" : d.gravite === "critique" ? "bg-ko" : d.gravite === "majeure" ? "bg-warn-mid" : "bg-neutral";
  return (
    <>
      <Callout className="mb-4">
        {e4!.total == null ? e4!.synthese : <>L'arbitre a examiné <b>{e4!.analyses}</b> désaccords représentatifs sur {e4!.total} et retenu{" "}
          <b>{plural(prog, "défaut du programme", "défauts du programme")}</b>. {e4!.synthese}</>}
      </Callout>
      {e4!.defauts.map((d, i) => (
        <motion.article key={i} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.06 }}
          className="mb-3 grid grid-cols-[5px_1fr] overflow-hidden rounded-2xl border border-line bg-surface shadow-card">
          <div className={rail(d)} />
          <div className="px-5 py-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="mr-1 font-display text-[16px] font-semibold">{d.titre}</span>
              <Badge ton="accent">{d.regle}</Badge>
              {d.coupable === "programme" ? <Badge ton={tonGravite(d.gravite)}>{d.gravite}</Badge> : <Badge>{COUPABLE[d.coupable] || d.coupable}</Badge>}
            </div>
            {d.explication && <p className="mt-2 max-w-[80ch] text-fg-2">{d.explication}</p>}
            <dl className="mt-2.5 flex flex-wrap gap-7 text-[13px]">
              <div><dt className="text-xs font-semibold text-fg-3">Attendu</dt><dd className="mt-0.5 text-ok">{d.attendu_exemple}</dd></div>
              <div><dt className="text-xs font-semibold text-fg-3">Obtenu</dt><dd className="mt-0.5 text-ko">{d.obtenu_exemple}</dd></div>
            </dl>
          </div>
        </motion.article>
      ))}
    </>
  );
}

function Ecran5() {
  const { e5, e5Vide } = useAnalyse();
  if (e5Vide) return <Callout>{e5Vide}</Callout>;
  const c = e5!;
  const plus = c.diff.filter((d) => d.t === "ajout").length, moins = c.diff.filter((d) => d.t === "retrait").length;
  const v = c.verification;
  const Ligne = ({ lbl, x }: { lbl: string; x: [number, number] }) => (
    <div className="flex items-center justify-between border-b border-line py-2.5 last:border-b-0">
      <span className="font-medium">{lbl}</span><Badge ton={x[0] === x[1] ? "ok" : "ko"}>{x[0]} / {x[1]}</Badge>
    </div>
  );
  return (
    <>
      {(c.diagnostics || []).map((d, i) => (
        <Card key={i} className="mb-4">
          <CardTitle extra={d.ligne ? <span className="rounded border border-line bg-surface-2 px-1.5 text-xs text-fg-2">ligne {d.ligne}</span> : null}>{d.defaut}</CardTitle>
          <div className="grid items-stretch gap-2 md:grid-cols-[1fr_26px_1fr_26px_1fr]">
            {[["Erreur", d.erreur], ["Défaut", d.defaut_code], ["Défaillance", d.defaillance]].map(([t, x], k) => (
              <div key={t} className="contents">
                {k > 0 && <div className="grid place-items-center text-fg-3"><ArrowRight className="size-4 rotate-90 md:rotate-0" /></div>}
                <div className="rounded-xl border border-line bg-surface-2 px-3.5 py-2.5">
                  <h4 className="mb-1 text-xs font-semibold text-accent">{t}</h4>
                  <p className="text-[13px]">{x}</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      ))}
      <div className="grid items-start gap-4 lg:grid-cols-[1.6fr_1fr]">
        <BlocCode titre="Correction" extra={`−${moins} / +${plus}`} diff={c.diff} />
        <Card>
          <CardTitle>Contrôle</CardTitle>
          <Ligne lbl="Test de confirmation" x={v.confirmation} />
          <Ligne lbl="Test de régression" x={v.regression} />
          <div className={cn("mt-3 flex items-center gap-2 rounded-lg px-3 py-2.5 text-[13px] font-semibold", v.accepte ? "bg-ok-soft text-ok" : "bg-ko-soft text-ko")}>
            {v.accepte ? <Check className="size-4" /> : <X className="size-4" />}{v.accepte ? "Correction acceptée" : "Correction refusée"}
          </div>
        </Card>
      </div>
    </>
  );
}

function Ecran6() {
  const r = useAnalyse((s) => s.resume)!;
  const aller = useApp((s) => s.aller);
  let ton: "ok" | "ko" | "neutre", titre: string, texte: string;
  if (!r.nb_desaccords) { ton = "ok"; titre = "Aucun défaut détecté"; texte = `Le programme et son jumeau donnent la même réponse sur les ${r.nb_cas} cas de test.`; }
  else if (!r.nb_defauts_programme) { ton = "neutre"; titre = "Aucun défaut du programme"; texte = "Les désaccords viennent du jumeau ou d'une règle ambiguë : aucune correction n'est nécessaire."; }
  else if (r.corrige) { ton = "ok"; titre = plural(r.nb_defauts_programme, "défaut trouvé et corrigé", "défauts trouvés et corrigés"); texte = "La correction a été validée par les tests de confirmation et de régression."; }
  else { ton = "ko"; titre = `${plural(r.nb_defauts_programme, "défaut trouvé", "défauts trouvés")}, correction refusée`; texte = "La correction proposée n'a pas passé toutes les vérifications : le code d'origine est conservé."; }
  const max = Math.max(1, ...r.techniques.map((t) => t.nb_desaccords || 0));
  return (
    <>
      <Card className="mb-4 flex flex-col gap-5 p-6 sm:flex-row sm:items-center">
        <motion.span initial={{ scale: 0.6 }} animate={{ scale: 1 }} transition={{ type: "spring", stiffness: 260, damping: 14 }}
          className={cn("grid size-14 shrink-0 place-items-center rounded-full text-white [&_svg]:size-7 [&_svg]:stroke-[2.5]",
            ton === "ok" ? "bg-ok shadow-[0_0_0_7px_var(--ok-soft)]" : ton === "ko" ? "bg-ko shadow-[0_0_0_7px_var(--ko-soft)]" : "bg-accent shadow-[0_0_0_7px_var(--accent-soft)]")}>
          {ton === "ko" ? <X /> : <Check />}
        </motion.span>
        <div><h3 className="text-[22px] font-bold">{titre}</h3><p className="text-fg-2">{texte}</p></div>
        <Button className="sm:ml-auto" onClick={() => aller("rapport")}><FileText />Ouvrir le rapport</Button>
      </Card>
      <div className="grid gap-3 md:grid-cols-3">
        <Tuile accent label="VeriTwin" valeur={plural(r.nb_defauts_programme, "défaut trouvé", "défauts trouvés")} />
        {r.verite_apres ? <Tuile label="Bugs réellement cachés" valeur={r.bugs_injectes.length} sous="dans cette version d'exemple" />
          : <Tuile label="Cas testés" valeur={r.nb_cas} />}
        <Tuile label="Correction" valeur={r.corrige ? "Validée" : r.nb_defauts_programme ? "Refusée" : "–"} />
      </div>
      <Depliable titre="Désaccords révélés par chaque technique de test">
        <Barres lignes={r.techniques.map((t) => ({ nom: t.nom, v: t.nb_desaccords || 0, max, gris: !t.ia, texte: `${t.nb_desaccords} / ${t.nb_cas}` }))} />
      </Depliable>
    </>
  );
}

/* ====================================================================== Parcours */
const ECRANS = [
  { titre: "Préparer les tests", explication: "L'IA choisit les entrées les plus utiles à tester.", attente: "L'IA conçoit les cas de test…", C: Ecran1 },
  { titre: "Écrire le jumeau", explication: "L'IA réécrit le programme sans voir le code : c'est notre oracle.", attente: "L'IA écrit le jumeau…", C: Ecran2 },
  { titre: "Comparer", explication: "Mêmes entrées pour les deux programmes : chaque désaccord est un bug possible.", attente: "Exécution des cas de test…", C: Ecran3 },
  { titre: "Juger", explication: "L'IA arbitre désigne le coupable de chaque désaccord.", attente: "L'arbitre examine les désaccords…", C: Ecran4 },
  { titre: "Réparer", explication: "L'IA corrige le code ; la correction n'est gardée que si les tests passent.", attente: "Le docteur diagnostique et corrige…", C: Ecran5 },
  { titre: "Résultat", attente: "Préparation du résultat…", C: Ecran6 },
];

function Parcours() {
  const a = useAnalyse();
  const n = a.ecran;
  const E = ECRANS[n - 1];

  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const t = (document.activeElement as HTMLElement)?.tagName;
      if (["TEXTAREA", "INPUT", "SELECT"].includes(t)) return;
      const s = useAnalyse.getState();
      if (e.key === "ArrowRight") s.allerA(s.ecran + 1);
      if (e.key === "ArrowLeft") s.allerA(s.ecran - 1);
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);

  return (
    <>
      <PageHeader
        titre={a.sujet?.nom || "Préparation…"}
        sousTitre={a.sujet && <span className="font-mono text-[13px] text-fg-3">{a.sujet.signature}</span>}
        actions={a.origine === "projet"
          ? <Button disabled={a.running} onClick={() => useApp.getState().aller("projet")}><ChevronLeft />Revenir au projet</Button>
          : <Button disabled={a.running} onClick={() => a.set({ vue: "choix" })}><ChevronLeft />Changer de programme</Button>} />
      <Frise />
      {a.erreur && <Alert>{a.erreur}</Alert>}
      <AnimatePresence mode="wait">
        <motion.div key={n} initial={{ opacity: 0, x: 12 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -12 }} transition={{ duration: 0.18 }}>
          <Ecran titre={E.titre} explication={E.explication} attente={E.attente} pret={a.pret.includes(n)}><E.C /></Ecran>
        </motion.div>
      </AnimatePresence>
      <div className="mt-8 flex items-center justify-between border-t border-line pt-5">
        <Button disabled={n === 1} onClick={() => a.allerA(n - 1)}><ChevronLeft />Précédent</Button>
        <span className="hidden text-xs text-fg-3 sm:block">Flèches ← → du clavier pour naviguer</span>
        {n < 6 && <Button variant="primary" onClick={() => a.allerA(n + 1)}
          className={cn(a.pret.includes(n) && a.pret.includes(n + 1) && "pulse-ring")}>Suivant<ChevronRight /></Button>}
        {n === 6 && <span />}
      </div>
    </>
  );
}

export function PageCode() {
  const vue = useAnalyse((s) => s.vue);
  return vue === "choix" ? <Choix /> : <Parcours />;
}
