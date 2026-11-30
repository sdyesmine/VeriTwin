/* Données échangées avec le serveur Flask (voir app.py et veritwin/pipeline.py). */

export type Entrees = Record<string, unknown>;

export interface Version { id: string; nom: string; desc: string; bugs?: string[] }
export interface Exemple {
  id: string; nom: string; domaine: string; fonction: string; params: string[];
  signature: string; spec: string; versions: Version[];
}
export interface Config {
  mode: string; modele: string; roles: Record<string, string>; erreur: string | null; exemples: Exemple[];
}

export interface EntreeJournal {
  n: number; role: string; etape: string; source: string; fournisseur: string; modele: string;
  duree: number; prompt: string; reponse: string;
}

export interface Technique {
  id: string; nom: string; ia: boolean; cours?: string; principe?: string; nb_cas: number; nb_desaccords?: number;
}
export interface TableDecision { conditions: string[]; colonnes: { valeurs: unknown[]; action: string }[] }
export interface AnalyseIA { ambiguites?: string[]; table_decision?: TableDecision }

export interface Cas { id: number; entrees: Entrees; techniques: string[] }
export interface Desaccord extends Cas { intention?: string; programme: string; jumeau: string }

export interface Defaut {
  titre: string; regle: string; coupable: "programme" | "jumeau" | "specification" | string;
  gravite: "critique" | "majeure" | "mineure" | string; explication: string;
  attendu_exemple: string; obtenu_exemple: string;
}
export interface Diagnostic { defaut: string; ligne?: number; erreur: string; defaut_code: string; defaillance: string; correction?: string }
export interface LigneDiff { t: "ajout" | "retrait" | "info" | "contexte"; texte: string }
export interface Verification { accepte: boolean; message: string; confirmation: [number, number]; regression: [number, number] }
export interface Correction { diagnostics: Diagnostic[]; diff: LigneDiff[]; verification: Verification }

export interface Synthese {
  sujet: { nom: string; signature: string };
  date: string; modele: string; roles: Record<string, string>;
  nb_cas: number; nb_desaccords: number; nb_defauts_programme: number; corrige: boolean;
  techniques: Technique[]; defauts: Defaut[]; synthese_arbitre: string;
  verification: Verification | null; verite_apres: [number, number] | null; bugs_injectes: unknown[];
  appels_ia: number; duree: number;
}

/* Mode site web */
export interface ScenarioWeb { id: number; titre: string; attendu?: string; statut?: string; nb_bugs?: number }
export interface BugWeb {
  id: string; titre: string; gravite: string; scenario: string; attendu: string; obtenu: string;
  etapes: string[]; source?: string; capture?: string;
}
export interface RapportWeb { id: string; scenarios: ScenarioWeb[]; bugs: BugWeb[]; duree: number; script_lignes: number }

/* Banc d'évaluation */
export interface LigneBanc {
  id: string; bugs: { id: string; regle: string; titre: string }[]; veritwin_detecte: boolean; corrige: boolean;
  techniques: Record<string, boolean>; duree: number;
}

/* Événement générique reçu par Server-Sent Events */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Evenement = { type: string } & Record<string, any>;

/* Mode projet (GitHub, archive .zip, dossier local), tous langages */
export interface FonctionProjet {
  nom: string; params: string[]; types: Record<string, string>; signature: string; signature_typee: string;
  ligne: number; doc: string; code: string; classe: string;
}
export interface FichierProjet { fichier: string; langage: string; test: boolean; fonctions: FonctionProjet[]; erreur: string | null }
export interface LangageProjet { id: string; nom: string; nb_fichiers: number; nb_fonctions: number; executable: boolean; raison: string | null }
export interface ProjetImporte {
  cle: string; nom: string; origine: string; detail: string; fichiers: FichierProjet[];
  nb_fichiers: number; nb_fonctions: number; nb_ignorees: number; tronque: boolean; langages: LangageProjet[];
}
