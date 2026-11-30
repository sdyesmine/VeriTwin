package com.banque;

public class Compte {
    /**
     * Solde après placement à intérêts composés.
     * R1. Si solde est négatif ou si annees est négatif, lever IllegalArgumentException.
     * R2. Taux de 2 % par an si solde est strictement inférieur à 1000 euros.
     * R3. Taux de 3 % par an si solde est supérieur ou égal à 1000 euros.
     * R4. Résultat : solde * (1 + taux) puissance annees, arrondi au centime.
     */
    public static double soldeFinal(double solde, int annees) {
        if (solde < 0 || annees < 0) throw new IllegalArgumentException("valeur négative");
        double taux = solde > Taux.SEUIL_PREMIUM ? Taux.PREMIUM : Taux.STANDARD;
        double resultat = solde * Math.pow(1 + taux, annees);
        return Math.round(resultat * 100) / 100.0;
    }
}
