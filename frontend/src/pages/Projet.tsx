import { useMemo, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { ChevronLeft, FileArchive, FileCode2, FolderOpen, FolderGit2, GitBranch, Play, Search, Upload } from "lucide-react";
import { cleFonction, useProjet, type SourceProjet } from "../store/projet";
import { useAnalyse } from "../store/analyse";
import { NOMS_LANGAGES, plural } from "../lib/format";
import { Alert, Badge, BlocCode, Button, Callout, Card, cn, Field, Input, PageHeader, Spinner, Textarea, Vide } from "../components/ui";

const SOURCES: { id: SourceProjet; nom: string; desc: string; icone: ReactNode }[] = [
  { id: "github", nom: "Dépôt GitHub", desc: "Adresse d'un dépôt public", icone: <GitBranch /> },
  { id: "zip", nom: "Archive .zip", desc: "Envoyée depuis votre ordinateur", icone: <FileArchive /> },
  { id: "local", nom: "Dossier local", desc: "Un chemin sur cet ordinateur", icone: <FolderOpen /> },
];

/* ====================================================================== Import */
function ZoneArchive() {
  const { importer, chargement } = useProjet();
  const [survol, setSurvol] = useState(false);
  const [nom, setNom] = useState<string | null>(null);
  const champ = useRef<HTMLInputElement>(null);
  const envoyer = (f?: File | null) => {
    if (!f) return;
    setNom(f.name);
    void importer(f);
  };
  return (
    <label
      onDragOver={(e) => { e.preventDefault(); setSurvol(true); }}
      onDragLeave={() => setSurvol(false)}
      onDrop={(e) => { e.preventDefault(); setSurvol(false); envoyer(e.dataTransfer.files[0]); }}
      className={cn("flex cursor-pointer flex-col items-center gap-2 rounded-xl border-[1.5px] border-dashed px-6 py-10 text-center transition-colors",
        survol ? "border-accent bg-accent-soft" : "border-line-strong hover:bg-surface-2", chargement && "pointer-events-none opacity-60")}>
      <input ref={champ} type="file" accept=".zip,application/zip" className="sr-only"
        onChange={(e) => { envoyer(e.target.files?.[0]); e.target.value = ""; }} />
      <span className="grid size-11 place-items-center rounded-xl bg-accent-soft text-accent">
        {chargement ? <Spinner /> : <Upload className="size-5" />}
      </span>
      <span className="font-semibold">{chargement && nom ? `Import de ${nom}…` : "Déposez une archive .zip ici"}</span>
      <span className="text-[13px] text-fg-3">ou cliquez pour la choisir (60 Mo au plus)</span>
    </label>
  );
}

function Import() {
  const p = useProjet();
  const carte = (actif: boolean) => cn("flex items-start gap-3 rounded-2xl border bg-surface p-4 text-left shadow-card transition-[border-color,box-shadow]",
    actif ? "border-accent shadow-[0_0_0_1px_var(--accent)_inset,0_0_0_4px_var(--accent-soft)]" : "border-line hover:border-line-strong");
  return (
    <>
      <PageHeader titre="Tester un projet"
        sousTitre="Importez un projet entier, choisissez une de ses fonctions : VeriTwin la teste dans son projet, avec ses vrais imports." />
      <div className="-mt-3 mb-5 flex max-w-[880px] flex-wrap items-center gap-1.5 text-[12.5px] text-fg-3">
        Langages exécutés :
        {["Python", "JavaScript", "TypeScript", "Java", "C#"].map((l) => <Badge key={l}>{l}</Badge>)}
        <span>· les autres sont détectés et signalés</span>
      </div>
      <div className="grid max-w-[880px] gap-3 sm:grid-cols-3">
        {SOURCES.map((s) => (
          <button key={s.id} onClick={() => p.set({ source: s.id, erreur: null })} className={carte(p.source === s.id)} aria-pressed={p.source === s.id}>
            <span className={cn("grid size-9 shrink-0 place-items-center rounded-lg [&_svg]:size-[18px]",
              p.source === s.id ? "bg-accent text-white" : "bg-accent-soft text-accent")}>{s.icone}</span>
            <span>
              <span className="block font-display text-[16px] font-semibold">{s.nom}</span>
              <span className="text-[13px] text-fg-2">{s.desc}</span>
            </span>
          </button>
        ))}
      </div>

      <Card className="mt-4 max-w-[880px] p-6">
        <AnimatePresence mode="wait">
          <motion.form key={p.source} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }}
            onSubmit={(e) => { e.preventDefault(); void p.importer(); }} className="flex flex-col gap-4">
            {p.source === "github" && (
              <Field label="Adresse du dépôt" htmlFor="projet-url"
                hint={<>Dépôt public. Pour une branche ou un sous-dossier : <span className="font-mono">…/tree/main/src</span></>}>
                <Input id="projet-url" type="url" spellCheck={false} placeholder="https://github.com/utilisateur/depot"
                  value={p.url} onChange={(e) => p.set({ url: e.target.value })} />
              </Field>
            )}
            {p.source === "zip" && <ZoneArchive />}
            {p.source === "local" && (
              <Field label="Chemin du dossier ou de l'archive .zip" htmlFor="projet-chemin"
                hint="Sur l'ordinateur où tourne VeriTwin. Le dossier est copié : l'original n'est jamais modifié.">
                <Input id="projet-chemin" spellCheck={false} className="font-mono text-[13px]" placeholder="C:\Users\…\mon-projet"
                  value={p.chemin} onChange={(e) => p.set({ chemin: e.target.value })} />
              </Field>
            )}
            {p.erreur && <Alert className="mb-0">{p.erreur}</Alert>}
            {p.source !== "zip" && (
              <div>
                <Button type="submit" variant="primary" size="lg" disabled={p.chargement}>
                  {p.chargement ? <Spinner className="size-4 border-white/40 border-t-white" /> : <FolderGit2 />}
                  {p.chargement ? (p.source === "github" ? "Téléchargement…" : "Copie du projet…") : "Importer le projet"}
                </Button>
              </div>
            )}
          </motion.form>
        </AnimatePresence>
      </Card>
      <p className="mt-4 max-w-[880px] text-[13px] text-fg-3">
        Le code du projet est exécuté sur cet ordinateur pendant les tests : n'importez que des projets de confiance.
      </p>
    </>
  );
}

/* ====================================================================== Explorateur */
function Explorateur() {
  const { projet, filtre, langage, voirTests, selection, specs, choisir, set } = useProjet();
  const executables = new Set(projet!.langages.filter((l) => l.executable).map((l) => l.id));
  const avecFonctions = projet!.langages.filter((l) => l.nb_fonctions > 0);
  const fichiers = useMemo(() => {
    const q = filtre.trim().toLowerCase();
    return projet!.fichiers
      .filter((f) => (voirTests || !f.test) && (!langage || f.langage === langage))
      .map((f) => ({ ...f, fonctions: q && !f.fichier.toLowerCase().includes(q) ? f.fonctions.filter((fn) => fn.nom.toLowerCase().includes(q)) : f.fonctions }))
      .filter((f) => f.fonctions.length || (!q && f.erreur));
  }, [projet, filtre, langage, voirTests]);
  const nbTests = projet!.fichiers.filter((f) => f.test && (!langage || f.langage === langage)).length;
  const puce = (actif: boolean) => cn("rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors",
    actif ? "border-accent bg-accent-soft text-accent" : "border-line text-fg-2 hover:border-line-strong");

  return (
    <Card className="flex flex-col overflow-hidden p-0 lg:sticky lg:top-6 lg:max-h-[calc(100vh-48px)]">
      <div className="border-b border-line p-3">
        <div className="relative">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-fg-3" />
          <Input aria-label="Filtrer les fonctions" placeholder="Filtrer par fichier ou fonction" className="h-10 pl-9"
            value={filtre} onChange={(e) => set({ filtre: e.target.value })} />
        </div>
        {avecFonctions.length > 1 && (
          <div className="mt-2.5 flex flex-wrap gap-1.5" role="group" aria-label="Filtrer par langage">
            <button className={puce(!langage)} aria-pressed={!langage} onClick={() => set({ langage: "" })}>Tous</button>
            {avecFonctions.map((l) => (
              <button key={l.id} className={puce(langage === l.id)} aria-pressed={langage === l.id}
                onClick={() => set({ langage: langage === l.id ? "" : l.id })}>{l.nom} <span className="font-normal opacity-70">{l.nb_fonctions}</span></button>
            ))}
          </div>
        )}
        {nbTests > 0 && (
          <label className="mt-2.5 flex cursor-pointer items-center gap-2 px-1 text-[13px] text-fg-2">
            <input type="checkbox" className="size-4 accent-[var(--accent)]" checked={voirTests} onChange={(e) => set({ voirTests: e.target.checked })} />
            Afficher les fichiers de tests ({nbTests})
          </label>
        )}
      </div>
      <div className="scroll-thin min-h-0 flex-1 overflow-auto py-2">
        {!fichiers.length && <p className="px-4 py-8 text-center text-[13px] text-fg-3">Aucune fonction ne correspond.</p>}
        {fichiers.map((f) => (
          <div key={f.fichier} className="px-2 pb-2">
            <div className="flex items-center gap-1.5 px-2 pt-1.5 pb-1 font-mono text-[11.5px] text-fg-3" title={f.fichier}>
              <FileCode2 className="size-3.5 shrink-0" /><span className="truncate">{f.fichier}</span>
              <span className={cn("ml-auto shrink-0 rounded border px-1 font-sans text-[10.5px] font-semibold",
                executables.has(f.langage) ? "border-line text-fg-3" : "border-warn-line text-warn")}
                title={executables.has(f.langage) ? undefined : projet!.langages.find((l) => l.id === f.langage)?.raison || undefined}>
                {NOMS_LANGAGES[f.langage] || f.langage}
              </span>
            </div>
            {f.erreur && <div className="px-2 pb-1 text-xs text-warn">{f.erreur}</div>}
            {f.fonctions.map((fn) => {
              const sel = selection?.fichier === f.fichier && selection.fonction === fn.nom;
              const aSpec = (specs[cleFonction(f.fichier, fn.nom)] || "").trim().length >= 20;
              return (
                <button key={fn.nom} onClick={() => choisir(f.fichier, fn.nom)} aria-current={sel}
                  className={cn("flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-left font-mono text-[12.5px] transition-colors",
                    sel ? "bg-accent-soft text-accent" : "text-fg hover:bg-surface-2", !executables.has(f.langage) && !sel && "text-fg-3")}>
                  <span className="truncate">{fn.signature}</span>
                  <span title={aSpec ? "Cahier des charges prêt" : "Cahier des charges à écrire"}
                    className={cn("ml-auto size-1.5 shrink-0 rounded-full", aSpec ? "bg-ok-mid" : "bg-line-strong")} />
                </button>
              );
            })}
          </div>
        ))}
      </div>
    </Card>
  );
}

function Detail() {
  const { projet, selection, specs, setSpec, lancer, erreurLancer, preparation } = useProjet();
  const running = useAnalyse((s) => s.running);
  const fichier = projet!.fichiers.find((f) => f.fichier === selection?.fichier);
  const fn = fichier?.fonctions.find((x) => x.nom === selection?.fonction);
  if (!fichier || !fn) {
    return <Card><Vide icone={<FileCode2 />} titre="Choisissez une fonction" texte="Sélectionnez à gauche la fonction du projet à vérifier." /></Card>;
  }
  const spec = specs[cleFonction(fichier.fichier, fn.nom)] || "";
  const lang = projet!.langages.find((l) => l.id === fichier.langage);
  const bloque = lang && !lang.executable ? lang.raison : null;
  return (
    <motion.div key={`${fichier.fichier}:${fn.nom}`} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.15 }}
      className="flex min-w-0 flex-col gap-4">
      <div>
        <div className="inline-block max-w-full truncate rounded-lg bg-code px-3.5 py-2 font-mono text-[13px] text-accent-bright">{fn.signature_typee}</div>
        <div className="mt-1.5 flex flex-wrap items-center gap-2 font-mono text-[12.5px] text-fg-3">
          <Badge ton="accent" className="font-sans">{lang?.nom || fichier.langage}</Badge>
          {fichier.fichier}, ligne {fn.ligne}{fn.classe && <> · {fn.classe}</>}
        </div>
      </div>
      <BlocCode titre="Code de la fonction" extra={plural(fn.code.split("\n").length, "ligne", "lignes")} code={fn.code} />
      <Card className="flex flex-col gap-4 p-6">
        <Field label="Cahier des charges" htmlFor="projet-spec"
          hint={fn.doc ? "Repris de la docstring : complétez-le avec les règles attendues, une par ligne si possible."
            : "Cette fonction n'a pas de docstring : décrivez ce qu'elle doit faire (règles, valeurs limites, erreurs attendues)."}>
          <Textarea id="projet-spec" rows={10} spellCheck={false} value={spec} onChange={(e) => setSpec(e.target.value)}
            placeholder={`Fonction ${fn.signature_typee}\nR1. …\nR2. …`} />
        </Field>
        {bloque && <Alert className="mb-0">{bloque}</Alert>}
        {erreurLancer && <Alert className="mb-0">{erreurLancer}</Alert>}
        <div className="flex flex-wrap items-center gap-3">
          <Button variant="primary" size="lg" onClick={lancer} disabled={preparation || running || !!bloque}>
            {preparation ? <Spinner className="size-4 border-white/40 border-t-white" /> : <Play className="fill-current" />}
            Lancer la vérification
          </Button>
          {running && <span className="text-[13px] text-fg-3">Une vérification est déjà en cours.</span>}
        </div>
      </Card>
    </motion.div>
  );
}

function Projet() {
  const { projet, fermer } = useProjet();
  const p = projet!;
  return (
    <>
      <PageHeader titre={p.nom}
        sousTitre={<span className="flex flex-wrap items-center gap-2"><Badge ton="accent">{p.origine}</Badge><span className="break-all font-mono text-[13px] text-fg-3">{p.detail}</span></span>}
        actions={<Button onClick={fermer}><ChevronLeft />Importer un autre projet</Button>} />
      <p className="mb-3 text-[14px] text-fg-2">
        <b className="text-fg">{plural(p.nb_fonctions, "fonction testable", "fonctions testables")}</b> dans {plural(p.nb_fichiers, "fichier de code", "fichiers de code")}
        {p.nb_ignorees > 0 && <span className="text-fg-3"> · {plural(p.nb_ignorees, "fonction Python ignorée", "fonctions Python ignorées")} (méthodes, sans paramètre, *args…)</span>}
      </p>
      <div className="mb-4 flex flex-wrap gap-2">
        {p.langages.map((l) => (
          <span key={l.id} title={l.raison || undefined}
            className={cn("inline-flex items-center gap-1.5 rounded-full border px-2.5 py-px text-xs font-semibold",
              l.executable ? "border-ok-line bg-ok-soft text-ok" : "border-warn-line bg-warn-soft text-warn")}>
            {l.nom}<span className="font-normal opacity-80">{plural(l.nb_fichiers, "fichier", "fichiers")}</span>
          </span>
        ))}
      </div>
      {p.langages.some((l) => !l.executable) && (
        <Callout className="mb-4">
          {p.langages.filter((l) => !l.executable).map((l) => <div key={l.id}><b>{l.nom}</b> : {l.raison}</div>)}
        </Callout>
      )}
      {p.tronque && <Callout className="mb-4">Projet très grand : seules les {p.nb_fonctions} premières fonctions sont listées.</Callout>}
      {p.nb_fonctions === 0
        ? <Card><Vide icone={<FileCode2 />} titre="Aucune fonction testable" texte="VeriTwin teste les fonctions (ou méthodes Java et C#) qui ont au moins un paramètre, dans les langages pris en charge." /></Card>
        : <div className="grid items-start gap-4 lg:grid-cols-[minmax(260px,340px)_minmax(0,1fr)]"><Explorateur /><Detail /></div>}
    </>
  );
}

export function PageProjet() {
  const projet = useProjet((s) => s.projet);
  return projet ? <Projet /> : <Import />;
}
