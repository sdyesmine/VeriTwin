import { ChevronLeft, FileText, Printer } from "lucide-react";
import { useApp } from "../store/app";
import { useAnalyse } from "../store/analyse";
import { COUPABLE, plural } from "../lib/format";
import { Button, Card, Logo, PageHeader, Vide } from "../components/ui";

export function PageRapport() {
  const aller = useApp((s) => s.aller);
  const r = useAnalyse((s) => s.resume);

  if (!r) return (
    <>
      <PageHeader titre="Rapport de test" />
      <Card><Vide icone={<FileText />} titre="Aucun rapport" texte="Lancez une vérification de code pour générer le rapport."
        action={<Button variant="primary" onClick={() => aller("analyse")}>Tester du code</Button>} /></Card>
    </>
  );

  const v = r.verification;
  const prog = r.defauts.filter((d) => d.coupable === "programme");
  const autres = r.defauts.filter((d) => d.coupable !== "programme");
  const vt = r.verite_apres;
  const th = "border-b border-[#e4e7ec] bg-[#f7f8fa] px-3 py-2 text-left text-xs font-semibold text-[#475467]";
  const td = "border-b border-[#e4e7ec] px-3 py-2 align-top";
  const h2 = "mt-8 mb-2.5 border-b border-[#e4e7ec] pb-1.5 text-[16px] font-bold";

  return (
    <>
      <div className="no-print">
        <PageHeader titre="Rapport de test" sousTitre="Rapport de synthèse de la dernière vérification de code, prêt à être exporté."
          actions={<>
            <Button onClick={() => aller("analyse")}><ChevronLeft />Retour</Button>
            <Button variant="primary" onClick={() => window.print()}><Printer />Exporter en PDF</Button>
          </>} />
      </div>
      <article className="print-sheet max-w-[920px] rounded-md bg-white px-6 py-10 text-[#101828] shadow-lift sm:px-14 sm:py-12 [color-scheme:light]">
        <div className="flex items-start justify-between border-b-2 border-[#171a2e] pb-4">
          <div>
            <h1 className="text-[26px] font-bold">Rapport de test</h1>
            <div className="mt-1 text-[#667085]">{r.sujet.nom}, <code className="font-mono text-[12.5px]">{r.sujet.signature}</code>, {r.date}</div>
          </div>
          <Logo className="size-9" />
        </div>

        <h2 className={h2}>En bref</h2>
        <ul className="list-disc pl-5 text-[#475467] [&_b]:text-[#101828]">
          <li className="my-1.5">{prog.length ? <><b>{plural(prog.length, "bug trouvé", "bugs trouvés")}</b> : {prog.map((d) => d.titre).join(" ; ")}.</> : <><b>Aucun bug trouvé</b> dans le programme.</>}</li>
          {v && <li className="my-1.5">{v.accepte ? <><b>Correction validée</b> : tous les cas fautifs sont réparés et rien d'autre n'est cassé.</> : <><b>Correction refusée</b> : {v.message}</>}</li>}
          {vt && <li className="my-1.5">{vt[0] === vt[1] ? "Le code final est identique à la version correcte." : `Le code final est identique à la version correcte sur ${vt[0]} cas sur ${vt[1]}.`}</li>}
        </ul>

        <h2 className={h2}>Bugs trouvés</h2>
        {prog.length ? (
          <table className="w-full text-[13px] [break-inside:avoid]">
            <thead><tr><th className={th}>Bug</th><th className={th}>Règle</th><th className={th}>Gravité</th><th className={th}>Exemple</th></tr></thead>
            <tbody>{prog.map((d, i) => (
              <tr key={i}><td className={td}><b>{d.titre}</b><div className="text-xs text-[#667085]">{d.explication}</div></td>
                <td className={td}>{d.regle}</td><td className={td}>{d.gravite}</td>
                <td className={`${td} text-xs`}>attendu : {d.attendu_exemple}<br />obtenu : {d.obtenu_exemple}</td></tr>))}
            </tbody>
          </table>
        ) : <p className="text-[#475467]">Aucun bug du programme.</p>}

        <h2 className={h2}>Correction</h2>
        {v ? (
          <table className="w-full text-[13px]"><tbody>
            <tr><td className={td}>Les cas fautifs sont réparés</td><td className={`${td} text-right font-mono`}>{v.confirmation[0]} / {v.confirmation[1]}</td></tr>
            <tr><td className={td}>Les cas qui marchaient marchent toujours</td><td className={`${td} text-right font-mono`}>{v.regression[0]} / {v.regression[1]}</td></tr>
            <tr><td className={td}><b>Décision</b></td><td className={`${td} text-right`}><b>{v.accepte ? "Validée" : "Refusée"}</b></td></tr>
          </tbody></table>
        ) : <p className="text-[#475467]">Aucune correction n'était nécessaire.</p>}

        <h2 className={h2}>Informations techniques</h2>
        <p className="my-1.5 text-[#475467]">{r.nb_cas} entrées testées, {r.nb_desaccords} désaccords entre le programme et la version de référence écrite par l'IA.
          {autres.length > 0 && <> Écarts non dus au programme : {autres.map((d) => `${d.titre} (${COUPABLE[d.coupable] || d.coupable})`).join(" ; ")}.</>}</p>
        <table className="w-full text-[13px]">
          <thead><tr><th className={th}>Technique</th><th className={`${th} text-right`}>Entrées</th><th className={`${th} text-right`}>Désaccords révélés</th></tr></thead>
          <tbody>{r.techniques.map((t) => (
            <tr key={t.id}><td className={td}>{t.nom}</td><td className={`${td} text-right font-mono`}>{t.nb_cas}</td><td className={`${td} text-right font-mono`}>{t.nb_desaccords}</td></tr>))}
          </tbody>
        </table>
        <p className="mt-3 text-xs text-[#667085]">Modèle : {Object.values(r.roles || {})[0] || r.modele}, {r.appels_ia} appels à l'IA, {String(r.duree).replace(".", ",")} s.</p>
      </article>
    </>
  );
}
