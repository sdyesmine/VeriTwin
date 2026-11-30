import type { Config, Evenement } from "./types";

export async function chargerConfig(): Promise<Config> {
  const r = await fetch("/api/config");
  if (!r.ok) throw new Error("Impossible de contacter le serveur VeriTwin.");
  return r.json();
}

/** POST JSON ; lève une Error avec le message du serveur en cas de refus. */
export async function postJson<T>(url: string, corps: unknown, messageDefaut: string): Promise<T> {
  let r: Response;
  try {
    r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) });
  } catch {
    throw new Error("Le serveur VeriTwin ne répond pas : lancez « python app.py ».");
  }
  if (r.status === 404) throw new Error("Le serveur utilise une ancienne version : arrêtez-le (Ctrl + C) puis relancez « python app.py ».");
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.erreur || messageDefaut);
  return d as T;
}

/**
 * Ouvre un flux Server-Sent Events. `onEvent` reçoit chaque événement décodé ;
 * `onCoupure` est appelé si la connexion tombe avant la fin. Renvoie la fonction de fermeture.
 */
export function ecouter(url: string, onEvent: (e: Evenement) => void, onCoupure: () => void) {
  const es = new EventSource(url);
  let ferme = false;
  const fermer = () => { ferme = true; es.close(); };
  es.onmessage = (m) => onEvent(JSON.parse(m.data));
  es.onerror = () => { if (!ferme) { fermer(); onCoupure(); } };
  return fermer;
}
