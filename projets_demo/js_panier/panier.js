import { SEUIL_REMISE, TAUX_REMISE } from "./regles.js";

/**
 * Total d'une ligne de panier, en euros.
 * R1. quantite doit être un entier supérieur ou égal à 1, sinon lever RangeError.
 * R2. prix doit être positif ou nul, sinon lever RangeError.
 * R3. Le total vaut prix * quantite.
 * R4. Si le total est supérieur ou égal à 100 euros, remise de 10 %.
 * R5. Le résultat est arrondi au centime.
 */
export function total(prix, quantite) {
  if (!Number.isInteger(quantite) || quantite < 1) throw new RangeError("quantité invalide");
  if (prix < 0) throw new RangeError("prix invalide");
  let t = prix * quantite;
  if (t > SEUIL_REMISE) t = t * (1 - TAUX_REMISE);
  return Math.round(t * 100) / 100;
}
