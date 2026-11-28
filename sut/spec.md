# Spécification — Module de tarification « ShopCalc »

## Fonction

`calculer_prix(total, nb_articles, vip)`

- `total` : montant du panier en euros (nombre décimal, au plus 2 décimales)
- `nb_articles` : nombre d'articles du panier (entier)
- `vip` : `True` si le client est membre du programme VIP, `False` sinon

Retourne le **prix final à payer**, en euros (nombre décimal à 2 décimales).

## Règles métier

**R1 — Validation.** Si `total` est strictement négatif ou si `nb_articles` est inférieur à 1, la fonction lève l'exception `ValueError`.

**R2 — Remise de volume.** Une remise de **10 %** est accordée si le total est **supérieur ou égal à 100 €**.

**R3 — Avantage VIP.** Un client VIP bénéficie de **5 % supplémentaires**, cumulables avec R2 : 15 % à partir de 100 €, 5 % en dessous de 100 €. Les pourcentages s'additionnent et s'appliquent au total.

**R4 — Remise lot.** Si le panier contient **au moins 10 articles**, **5 €** supplémentaires sont déduits, après application de R2 et R3. Le montant ne peut jamais devenir négatif (minimum 0 €).

**R5 — Livraison.** Si le montant obtenu **après toutes les remises** est **strictement inférieur à 50 €**, des frais de livraison de **4,90 €** sont ajoutés. Sinon, la livraison est gratuite.

**R6 — Arrondi.** Le résultat est arrondi au centime le plus proche ; une demi-unité (0,005 €) est arrondie au centime supérieur. Les calculs intermédiaires doivent être exacts (pas d'erreur d'arrondi due aux nombres flottants).
