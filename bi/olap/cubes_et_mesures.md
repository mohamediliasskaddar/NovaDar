# Lot 4 — Cubes et règles d'agrégation

Architecture OLAP retenue : **ROLAP sur PostgreSQL** (les cubes sont des vues /
requêtes sur la constellation ; les agrégats les plus lus sont matérialisés en
`semantique.mv_*`, modèles dbt reconstruits à chaque publication atomique).
Justification : un seul moteur déjà administré, volumétrie modeste (~900 k lignes),
pas de copie MOLAP à synchroniser ; l'équivalent Power BI « mode Import » serait
un MOLAP reconstruit à chaque rafraîchissement — sans bénéfice ici.

## Cube 1 — Ventes et retours
- Faits : `fait_vente` + `fait_retour` (r_agg par ligne pour éviter tout fan-out).
- Dimensions : Date (vente ; retour en rôle), Produit (→ sous-catégorie → catégorie, version SCD2 du fournisseur), Client, Géographie, Canal, Motif (retours).
- Mesures : unités vendues (Σ `quantite`), unités retournées (Σ, rattachées à la vente), unités défectueuses (Σ `quantite_defaut`), montant net / remboursé (Σ DH).
- Ratios calculés **après** agrégation : taux de retour = Σ retournées ÷ Σ vendues au niveau demandé ; coût des remboursements = Σ remboursé ÷ Σ vendues × 100.

## Cube 2 — Livraison
- Fait : `fait_livraison` (instantané cumulatif, grain commande).
- Dimensions : Date ×3 rôles (expédition, promise, livraison), Transporteur, Géographie, Canal, Client. Le produit se retrouve par la commande dans `fait_vente` (drill-across).
- Mesures : colis livrés (Σ `est_livree`), à temps (Σ `est_a_temps`), endommagés (Σ `est_endommage`) — indicateurs 0/1 additifs.
- Ratios après agrégation : % à temps, % endommagés. Période de référence des repères : **mois de commande** (A06).

## Cube 3 — Satisfaction
- Faits : `fait_avis`, `fait_reponse_nps`, `fait_ticket`, `fait_satisfaction_produit_mois`, `fait_theme_verbatim`.
- Dimensions : Date, Produit, Client, Géographie, Canal, Source d'avis, Thème (pont pondéré), Catégorie/Priorité (tickets).
- Mesures : avis (COUNT), avis négatifs (Σ `est_negatif`), note = Σ `note_sur5` ÷ COUNT, promoteurs/détracteurs/passifs (Σ des 0/1), réponses (COUNT), tickets (COUNT), délai médian (percentile sur les tickets clos — non ré-agrégeable, toujours recalculé depuis les lignes).
- **NPS mesuré uniquement depuis ses composantes** : (Σ promoteurs − Σ détracteurs) ÷ Σ réponses à chaque niveau ; jamais une moyenne de scores ni une moyenne de NPS régionaux.
- Thèmes : pondérés par le pont (Σ `poids`) — un avis multi-thèmes compte pour 1 au total.

Agrégats matérialisés : `semantique.mv_vente_mois_categorie`,
`semantique.mv_livraison_mois_transporteur` (mois de commande × transporteur × région).
