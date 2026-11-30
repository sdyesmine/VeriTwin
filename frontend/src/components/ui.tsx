import { useEffect, useRef, useState, type ButtonHTMLAttributes, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { AlertTriangle, ChevronDown, X } from "lucide-react";
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import { codeHtml, diffHtml } from "../lib/format";
import type { LigneDiff } from "../lib/types";

export const cn = (...a: Parameters<typeof clsx>) => twMerge(clsx(a));

/* ---------------------------------------------------------------- Logo */
export function Logo({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <rect width="32" height="32" rx="8" fill="var(--accent)" />
      <path d="M6 20c3-8 7-8 10 0s7 8 10 0" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M6 13c3-8 7-8 10 0s7 8 10 0" fill="none" stroke="#fff" strokeOpacity=".5" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}

/* ---------------------------------------------------------------- Boutons */
type BtnProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "ghost" | "danger"; size?: "sm" | "md" | "lg" };
export function Button({ variant = "secondary", size = "md", className, children, ...p }: BtnProps) {
  return (
    <button
      {...p}
      className={cn(
        "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-[9px] font-semibold transition-[background,border-color,transform,box-shadow] duration-150 active:translate-y-px disabled:opacity-50 disabled:active:translate-y-0 [&_svg]:size-4",
        size === "sm" && "h-8 px-3 text-[13px]",
        size === "md" && "h-10 px-4",
        size === "lg" && "h-12 px-6 text-[15px] rounded-[11px]",
        variant === "primary" && "bg-accent text-white shadow-[0_1px_0_rgb(255_255_255/.18)_inset,0_8px_20px_-8px_rgb(91_63_214/.6)] hover:bg-accent-strong",
        variant === "secondary" && "border border-line-strong bg-surface text-fg hover:border-fg-3 hover:bg-surface-2",
        variant === "ghost" && "text-fg-2 hover:bg-surface-3 hover:text-fg",
        variant === "danger" && "border border-ko-line bg-ko-soft text-ko hover:border-ko",
        className,
      )}
    >
      {children}
    </button>
  );
}

/* ---------------------------------------------------------------- Surfaces */
export function Card({ className, children, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div {...p} className={cn("rounded-2xl border border-line bg-surface p-5 shadow-card", className)}>{children}</div>;
}

export function CardTitle({ children, extra, className }: { children: ReactNode; extra?: ReactNode; className?: string }) {
  return (
    <div className={cn("mb-3 flex items-center gap-2", className)}>
      <h3 className="text-[15px] font-semibold">{children}</h3>
      {extra && <div className="ml-auto flex items-center gap-2">{extra}</div>}
    </div>
  );
}

type Ton = "ok" | "ko" | "warn" | "accent" | "neutre";
const TONS: Record<Ton, string> = {
  ok: "border-ok-line bg-ok-soft text-ok",
  ko: "border-ko-line bg-ko-soft text-ko",
  warn: "border-warn-line bg-warn-soft text-warn",
  accent: "border-accent-line bg-accent-soft text-accent",
  neutre: "border-line bg-surface-2 text-fg-2",
};
export function Badge({ ton = "neutre", children, className, title }: { ton?: Ton; children: ReactNode; className?: string; title?: string }) {
  return (
    <span title={title} className={cn("inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-px text-xs font-semibold", TONS[ton], className)}>
      {children}
    </span>
  );
}
export const tonGravite = (g: string): Ton => (g === "critique" ? "ko" : g === "majeure" ? "warn" : "neutre");

export function Spinner({ className }: { className?: string }) {
  return <span className={cn("inline-block size-5 shrink-0 animate-spin rounded-full border-2 border-line-strong border-t-accent", className)} />;
}

export function Alert({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }}
      className={cn("mb-4 flex items-start gap-3 rounded-xl border border-ko-line bg-ko-soft px-4 py-3 font-medium text-ko", className)}>
      <AlertTriangle className="mt-0.5 size-[18px] shrink-0" />
      <div>{children}</div>
    </motion.div>
  );
}

export function Callout({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("rounded-xl border border-accent-line bg-accent-soft px-4 py-3 text-fg-2 [&_b]:text-fg", className)}>{children}</div>;
}

/* ---------------------------------------------------------------- En-tête de page */
export function PageHeader({ titre, sousTitre, actions }: { titre: ReactNode; sousTitre?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="mb-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        <h1 className="text-[28px] leading-tight font-bold tracking-[-0.025em] sm:text-[32px]">{titre}</h1>
        {sousTitre && <div className="mt-2 max-w-[68ch] text-[15px] text-fg-2">{sousTitre}</div>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-3">{actions}</div>}
    </header>
  );
}

/* ---------------------------------------------------------------- Formulaires */
export function Field({ label, htmlFor, children, hint }: { label: ReactNode; htmlFor?: string; children: ReactNode; hint?: ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={htmlFor} className="text-[13px] font-semibold text-fg">{label}</label>
      {children}
      {hint && <p className="text-xs text-fg-3">{hint}</p>}
    </div>
  );
}
const champ = "w-full rounded-[9px] border border-line-strong bg-surface text-fg placeholder:text-fg-3/70 transition-[border-color,box-shadow] focus:border-accent focus:shadow-[0_0_0_3px_var(--accent-soft)] focus:outline-none";
export function Input(p: React.InputHTMLAttributes<HTMLInputElement>) {
  return <input {...p} className={cn(champ, "h-11 px-3", p.className)} />;
}
export function Textarea(p: React.TextareaHTMLAttributes<HTMLTextAreaElement> & { code?: boolean }) {
  const { code, ...rest } = p;
  return <textarea {...rest} className={cn(champ, "resize-y px-3 py-2.5 leading-relaxed scroll-thin",
    code && "border-code bg-code font-mono text-[12.5px] text-code-fg placeholder:text-code-ln [tab-size:4]", p.className)} />;
}
export function Select({ className, children, ...p }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <div className={cn("relative", className)}>
      <select {...p} className={cn(champ, "h-10 w-full appearance-none pr-9 pl-3")}>{children}</select>
      <ChevronDown className="pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 text-fg-3" />
    </div>
  );
}

/* ---------------------------------------------------------------- Dépliable */
export function Depliable({ titre, children, defaut = false, className }: { titre: ReactNode; children: ReactNode; defaut?: boolean; className?: string }) {
  const [ouvert, setOuvert] = useState(defaut);
  return (
    <div className={cn("mt-5 rounded-2xl border border-line bg-surface", className)}>
      <button onClick={() => setOuvert(!ouvert)} aria-expanded={ouvert}
        className="flex w-full items-center gap-2.5 px-5 py-3.5 text-left text-[13.5px] font-semibold text-fg-2 hover:text-accent">
        <ChevronDown className={cn("size-4 transition-transform", !ouvert && "-rotate-90")} />
        {titre}
      </button>
      <AnimatePresence initial={false}>
        {ouvert && (
          <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }} className="overflow-hidden">
            <div className="px-5 pt-1 pb-5">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/* ---------------------------------------------------------------- Chiffres */
/** Compteur animé (respecte « réduire les animations »). */
export function Compteur({ valeur }: { valeur: number }) {
  const [v, setV] = useState(valeur);
  const prec = useRef(valeur);
  useEffect(() => {
    const debut = prec.current, delta = valeur - debut;
    prec.current = valeur;
    if (!delta || matchMedia("(prefers-reduced-motion: reduce)").matches) { setV(valeur); return; }
    const t0 = performance.now();
    let raf = 0;
    const pas = (t: number) => {
      const k = Math.min(1, (t - t0) / 600);
      setV(Math.round(debut + delta * (1 - Math.pow(1 - k, 3))));
      if (k < 1) raf = requestAnimationFrame(pas);
    };
    raf = requestAnimationFrame(pas);
    return () => cancelAnimationFrame(raf);
  }, [valeur]);
  return <>{v}</>;
}

export function Tuile({ label, valeur, sous, accent, icone }: { label: string; valeur: ReactNode; sous?: ReactNode; accent?: boolean; icone?: ReactNode }) {
  return (
    <div className={cn("rounded-2xl border p-5 shadow-card",
      accent ? "border-ink bg-ink text-ink-fg dark:border-accent-line" : "border-line bg-surface")}>
      <div className={cn("flex items-center gap-2 text-[13px] font-semibold [&_svg]:size-4", accent ? "text-accent-bright" : "text-fg-2")}>{icone}{label}</div>
      <div className={cn("mt-1 font-display text-[32px] leading-tight font-bold tracking-[-0.03em] tabular-nums", accent && "text-white")}>{valeur}</div>
      {sous && <div className={cn("text-[12.5px]", accent ? "text-ink-fg-2" : "text-fg-3")}>{sous}</div>}
    </div>
  );
}

/* ---------------------------------------------------------------- Barres horizontales */
export function Barres({ lignes }: { lignes: { nom: string; v: number; max: number; gris?: boolean; texte: string }[] }) {
  return (
    <div className="flex flex-col gap-3">
      {lignes.map((l) => (
        <div key={l.nom} className="grid grid-cols-[minmax(110px,170px)_1fr_64px] items-center gap-3 text-[13px]">
          <span className="truncate" title={l.nom}>{l.nom}</span>
          <div className="h-2.5 overflow-hidden rounded-full bg-surface-3">
            <motion.div initial={{ width: 0 }} animate={{ width: `${(100 * l.v) / Math.max(1, l.max)}%` }} transition={{ duration: 0.6, ease: "easeOut" }}
              className={cn("h-full rounded-full", l.gris ? "bg-neutral" : "bg-accent")} />
          </div>
          <span className="text-right font-mono text-xs text-fg-2">{l.texte}</span>
        </div>
      ))}
    </div>
  );
}

/* ---------------------------------------------------------------- Code */
export function BlocCode({ titre, extra, code, diff, className }: { titre: string; extra?: ReactNode; code?: string; diff?: LigneDiff[]; className?: string }) {
  return (
    <div className={cn("overflow-hidden rounded-2xl border border-line shadow-card", className)}>
      <div className="flex items-center justify-between gap-3 border-b border-line bg-surface-2 px-4 py-2.5 text-[13px] font-semibold">
        <span>{titre}</span>{extra && <span className="font-mono text-xs font-normal text-fg-3">{extra}</span>}
      </div>
      <div className="scroll-thin max-h-[520px] overflow-auto bg-code text-code-fg"
        dangerouslySetInnerHTML={{ __html: diff ? diffHtml(diff) : codeHtml(code || "") }} />
    </div>
  );
}

/* ---------------------------------------------------------------- Agrandissement d'image */
export function Zoom({ src, onClose }: { src: string | null; onClose: () => void }) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);
  return (
    <AnimatePresence>
      {src && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}
          className="fixed inset-0 z-50 grid cursor-zoom-out place-items-center bg-[rgb(10_12_24/.86)] p-6 backdrop-blur-sm">
          <motion.img initial={{ scale: 0.96 }} animate={{ scale: 1 }} exit={{ scale: 0.96 }} src={src} alt="Capture agrandie"
            className="max-h-[90vh] max-w-[92vw] rounded-xl shadow-lift" />
          <button aria-label="Fermer" className="absolute top-5 right-5 rounded-full bg-white/10 p-2 text-white hover:bg-white/20"><X className="size-5" /></button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

/* ---------------------------------------------------------------- État vide */
export function Vide({ icone, titre, texte, action }: { icone: ReactNode; titre: string; texte: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-14 text-center">
      <div className="mb-4 grid size-12 place-items-center rounded-2xl bg-accent-soft text-accent [&_svg]:size-6">{icone}</div>
      <div className="font-display text-[17px] font-semibold">{titre}</div>
      <p className="mt-1 max-w-sm text-fg-3">{texte}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
