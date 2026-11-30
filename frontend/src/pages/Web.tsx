import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Bot, Bug, Check, ChevronLeft, Plus, CircleCheck, Clock, Download, ListChecks, Play, X } from "lucide-react";
import { AUTRE, PRESETS, useWeb } from "../store/web";
import { dureeTexte, plural } from "../lib/format";
import type { BugWeb } from "../lib/types";
import { Alert, Badge, Button, Callout, Card, cn, Field, Input, PageHeader, Spinner, tonGravite, Tuile, Zoom } from "../components/ui";

function Formulaire() {
  const w = useWeb();
  // Modifier un champ garde la carte « Un autre site » sélectionnée, mais désélectionne un site préréglé
  const libre = w.preset === AUTRE ? AUTRE : null;
  const carte = (actif: boolean) => cn("rounded-2xl border bg-surface p-4 text-left shadow-card transition-[border-color,box-shadow]",
    actif ? "border-accent shadow-[0_0_0_1px_var(--accent)_inset,0_0_0_4px_var(--accent-soft)]" : "border-line hover:border-line-strong");
  return (
    <>
      <PageHeader titre="Tester un site web" sousTitre="L'IA ouvre le site, le teste comme un utilisateur et signale les bugs." />
      <div className="grid max-w-[880px] gap-3 sm:grid-cols-3">
        {PRESETS.map((p) => (
          <button key={p.id} onClick={() => w.choisirPreset(p.id)} className={carte(w.preset === p.id)}>
            <div className="flex items-center gap-2 font-display text-[16px] font-semibold">
              {p.nom}{w.preset === p.id && <Check className="ml-auto size-4 text-accent" />}
            </div>
            <div className="mt-0.5 text-[13px] text-fg-2">{p.desc}</div>
          </button>
        ))}
        <button onClick={() => { w.choisirPreset(AUTRE); setTimeout(() => document.getElementById("web-url")?.focus(), 0); }}
          className={carte(w.preset === AUTRE)}>
          <div className="flex items-center gap-2 font-display text-[16px] font-semibold">
            {w.preset === AUTRE ? <>Un autre site<Check className="ml-auto size-4 text-accent" /></> : <><Plus className="size-4 text-accent" />Un autre site</>}
          </div>
          <div className="mt-0.5 text-[13px] text-fg-2">N'importe quelle adresse</div>
        </button>
      </div>

      <Card className="mt-4 flex max-w-[880px] flex-col gap-4 p-6">
        <Field label="Adresse du site" htmlFor="web-url">
          <Input id="web-url" type="url" spellCheck={false} placeholder="https://" value={w.url}
            onChange={(e) => w.set({ url: e.target.value, preset: libre })} />
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={<>Identifiant <span className="font-normal text-fg-3">(facultatif)</span></>} htmlFor="web-id">
            <Input id="web-id" spellCheck={false} autoComplete="off" value={w.identifiant} onChange={(e) => w.set({ identifiant: e.target.value, preset: libre })} />
          </Field>
          <Field label={<>Mot de passe <span className="font-normal text-fg-3">(facultatif)</span></>} htmlFor="web-mdp">
            <Input id="web-mdp" spellCheck={false} autoComplete="off" value={w.motDePasse} onChange={(e) => w.set({ motDePasse: e.target.value, preset: libre })} />
          </Field>
        </div>
        <Field label={<>Que faut-il tester ? <span className="font-normal text-fg-3">(facultatif)</span></>} htmlFor="web-consignes">
          <Input id="web-consignes" placeholder="Connexion, catalogue, panier et commande" value={w.consignes} onChange={(e) => w.set({ consignes: e.target.value })} />
        </Field>
        <label className="flex cursor-pointer items-center gap-2.5 text-[13.5px] text-fg-2">
          <input type="checkbox" className="size-4 accent-[var(--accent)]" checked={w.visible} onChange={(e) => w.set({ visible: e.target.checked })} />
          Ouvrir une fenêtre Chrome visible pendant le test
        </label>
      </Card>

      <div className="mt-5 max-w-[880px]">
        {w.erreurForm && <Alert>{w.erreurForm}</Alert>}
        <Button variant="primary" size="lg" onClick={w.lancer}><Play className="fill-current" />Lancer le test</Button>
      </div>
    </>
  );
}

function IconeScenario({ statut }: { statut?: string }) {
  if (statut === "en_cours") return <Spinner className="size-[18px] border-[1.5px]" />;
  const base = "grid size-[18px] shrink-0 place-items-center rounded-full [&_svg]:size-3 [&_svg]:stroke-[3]";
  if (statut === "reussi") return <span className={cn(base, "bg-ok text-white")}><Check /></span>;
  if (statut === "echec") return <span className={cn(base, "bg-ko text-white")}><X /></span>;
  if (statut === "incomplet") return <span className={cn(base, "bg-neutral")} />;
  return <span className={cn(base, "border-[1.5px] border-line-strong")} />;
}

const pointGravite = (g: string) => cn("mt-1.5 size-2.5 shrink-0 rounded-full",
  g === "critique" ? "bg-ko shadow-[0_0_0_3px_var(--ko-soft)]" : g === "majeure" ? "bg-warn-mid" : "bg-neutral");

function CarteBug({ b, capture, onZoom }: { b: BugWeb; capture?: string; onZoom: (s: string) => void }) {
  const src = capture ? `data:image/jpeg;base64,${capture}` : null;
  return (
    <article className="mb-3 grid gap-5 rounded-2xl border border-line bg-surface p-4 shadow-card md:grid-cols-[300px_minmax(0,1fr)]">
      {src ? <img src={src} alt="Capture au moment du bug" onClick={() => onZoom(src)}
        className="w-full cursor-zoom-in rounded-lg border border-line transition-opacity hover:opacity-90" />
        : <div className="grid aspect-[16/10] place-items-center rounded-lg bg-surface-2 text-fg-3">Pas de capture</div>}
      <div>
        <h3 className="flex flex-wrap items-center gap-2 text-[17px] font-semibold">
          <span className={pointGravite(b.gravite).replace("mt-1.5", "")} />{b.titre}
          <Badge ton={tonGravite(b.gravite)}>{b.gravite}</Badge>
          {b.source === "automatique" && <Badge>détection automatique</Badge>}
        </h3>
        <div className="mt-1 mb-3 text-[13px] text-fg-3">{b.scenario}</div>
        <dl className="grid grid-cols-[80px_1fr] gap-x-3 gap-y-1.5 text-[13.5px]">
          <dt className="text-fg-3">Attendu</dt><dd className="text-ok">{b.attendu}</dd>
          <dt className="text-fg-3">Obtenu</dt><dd className="text-ko">{b.obtenu}</dd>
        </dl>
        {b.etapes.length > 0 && (
          <details className="mt-3 text-[13px] text-fg-2">
            <summary className="cursor-pointer font-medium text-accent">Étapes pour reproduire</summary>
            <ol className="mt-1.5 list-decimal pl-5">{b.etapes.map((x, i) => <li key={i}>{x}</li>)}</ol>
          </details>
        )}
      </div>
    </article>
  );
}

function Suivi() {
  const w = useWeb();
  const [zoom, setZoom] = useState<string | null>(null);
  const captures = Object.fromEntries(w.bugs.map((b) => [b.id, b.capture]));
  const ordre: Record<string, number> = { critique: 0, majeure: 1, mineure: 2 };
  const r = w.rapport;

  return (
    <>
      <PageHeader
        titre={w.titre}
        sousTitre={<span className="flex items-center gap-2">{w.running ? <Spinner className="size-3.5" /> : w.erreur ? <X className="size-4 text-ko" /> : <CircleCheck className="size-4 text-ok" />}{w.phase}</span>}
        actions={<Button disabled={w.running} onClick={() => w.set({ vue: "form" })}><ChevronLeft />Nouveau test</Button>} />

      {w.erreur && <Alert>{w.erreur}</Alert>}

      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <div className="overflow-hidden rounded-2xl border border-line-strong bg-surface shadow-lift">
            <div className="flex items-center gap-2 border-b border-line bg-surface-3 px-3.5 py-2.5">
              <i className="size-[11px] rounded-full bg-[#f17d7d]" /><i className="size-[11px] rounded-full bg-[#f2c063]" /><i className="size-[11px] rounded-full bg-[#6ccf8f]" />
              <span className="ml-2.5 flex-1 truncate rounded-full border border-line bg-surface px-3.5 py-1 font-mono text-xs text-fg-2">{w.urlCourante || "about:blank"}</span>
            </div>
            <div className="relative aspect-[1280/800] bg-surface-2">
              {w.capture ? <img src={`data:image/jpeg;base64,${w.capture}`} alt="Écran du navigateur piloté par l'agent" className="size-full object-cover object-top" />
                : <div className="absolute inset-0 grid place-items-center text-fg-3"><span className="flex items-center gap-3"><Spinner />Ouverture du navigateur…</span></div>}
            </div>
          </div>
          <AnimatePresence mode="wait">
            {w.action && <motion.div key={w.action} initial={{ opacity: 0, y: 3 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
              className="mt-3.5 text-[14.5px] font-medium">{w.action}</motion.div>}
          </AnimatePresence>
          <div className="mt-2 flex items-baseline gap-2.5 text-[13.5px] text-fg-2">
            <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-accent px-2.5 py-px text-[11.5px] font-semibold text-white"><Bot className="size-3" />Agent</span>
            <span>{w.pensee}</span>
          </div>
        </div>

        <aside className="flex flex-col gap-4">
          <Card className="p-4">
            <div className="mb-2 flex items-center gap-2 font-display text-[15px] font-semibold">
              <ListChecks className="size-4 text-fg-3" />Scénarios
              {w.scenarios && <span className="font-mono text-xs font-normal text-fg-3">{w.scenarios.length}</span>}
            </div>
            {w.scenarios ? (
              <ol>{w.scenarios.map((s) => (
                <li key={s.id} title={s.attendu} className={cn("flex items-start gap-2.5 border-b border-line py-2.5 text-[13.5px] last:border-b-0",
                  s.statut === "en_cours" && "font-semibold")}>
                  <IconeScenario statut={s.statut} /><span className="flex-1">{s.titre}</span>
                  {!!s.nb_bugs && <span className="text-xs font-semibold whitespace-nowrap text-ko">{plural(s.nb_bugs, "bug", "bugs")}</span>}
                </li>))}
              </ol>
            ) : <p className="text-[13px] text-fg-3">L'agent découvre le site…</p>}
          </Card>
          <Card className="p-4">
            <div className="mb-2 flex items-center gap-2 font-display text-[15px] font-semibold">
              <Bug className="size-4 text-fg-3" />Bugs trouvés
              <span className={cn("ml-auto grid h-6 min-w-7 place-items-center rounded-full px-2 font-sans text-[12.5px] font-bold",
                w.bugs.length ? "bg-ko text-white" : "bg-surface-3 text-fg-3")}>{w.bugs.length}</span>
            </div>
            {w.bugs.length ? (
              <ul className="scroll-thin max-h-[330px] overflow-auto">
                <AnimatePresence initial={false}>
                  {w.bugs.map((b) => (
                    <motion.li key={b.id} initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }}
                      className="flex items-start gap-2.5 border-b border-line py-2.5 text-[13.5px] last:border-b-0">
                      <span className={pointGravite(b.gravite)} /><span>{b.titre}</span>
                    </motion.li>))}
                </AnimatePresence>
              </ul>
            ) : <p className="text-[13px] text-fg-3">Aucun pour l'instant.</p>}
          </Card>
        </aside>
      </div>

      {r && (
        <motion.section initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mt-8">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Tuile label="Scénarios testés" valeur={r.scenarios.length} icone={<ListChecks />} />
            <Tuile label="Réussis" valeur={`${r.scenarios.filter((s) => s.statut === "reussi").length} / ${r.scenarios.length}`} icone={<CircleCheck />} />
            <Tuile accent label="Bugs trouvés" valeur={r.bugs.length} icone={<Bug />} />
            <Tuile label="Durée" valeur={dureeTexte(r.duree)} icone={<Clock />} />
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-3.5">
            <a href={`/api/web/script/${r.id}`} download="test_site_veritwin.py"
              className="inline-flex h-10 items-center gap-2 rounded-[9px] bg-accent px-4 font-semibold text-white hover:bg-accent-strong">
              <Download className="size-4" />Télécharger les tests automatisés</a>
            <span className="text-[13px] text-fg-3">{r.script_lignes} lignes, pytest + Playwright, à relancer après chaque modification du site</span>
          </div>
          <h2 className="mt-8 mb-3.5 text-[22px] font-bold">Rapport de bugs</h2>
          {r.bugs.length ? [...r.bugs].sort((a, b) => (ordre[a.gravite] ?? 3) - (ordre[b.gravite] ?? 3))
            .map((b) => <CarteBug key={b.id} b={b} capture={captures[b.id] || b.capture} onZoom={setZoom} />)
            : <Callout>Aucun bug trouvé sur les scénarios testés.</Callout>}
        </motion.section>
      )}
      <Zoom src={zoom} onClose={() => setZoom(null)} />
    </>
  );
}

export function PageWeb() {
  const vue = useWeb((s) => s.vue);
  return vue === "form" ? <Formulaire /> : <Suivi />;
}
