# Rapport de solution — NovaDar, Voix du Client

*Résumé.* En 2025, le taux de retour de NovaDar passe de 5,2 % à 6,8 % et le NPS
de 39,9 à 36,6. Le système construit ici — entrepôt décisionnel complet, piloté
par la question de la directrice générale — démontre deux causes : **la gamme
Vitalis**, dont le taux de retour bondit à 22,9 % après le changement de
fournisseur F03→F07 du 01/03/2025 (63,9 % de la hausse des unités retournées),
et **la livraison du Sud** confiée à SahelLog (70,9 % à temps au S2 2025, NPS
régional tombé à 21,2). Dix-neuf modèles dbt de faits/dimensions, 14 analyses
OLAP, 26 tests verts, un classifieur de thèmes (F1 0,92) et un assistant
supervisé évalué à 40/40 soutiennent la note de décision (options A/B dans
l'enveloppe de 1,5 MDH).

## 1. Problématique, besoins et gouvernance (lot 1)

La question de la DG (« que se passe-t-il, sur quelles causes agir, quelle part
du budget qualité 2026 ? ») est déclinée en 5 décisions et **14 questions
d'analyse** (matrice des besoins, `rapport/lot1_besoins_gouvernance.md`), puis
en **8 KPI** dotés de fiches (formule, source, cible, seuil, responsable),
dont 3 avancés. Définitions arbitrées et vérifiées contre les repères :
retours rattachés à la **date de vente**, client unique par MDM (700 doublons),
avis sans texte conservé pour la note, notes converties /5, NPS par composantes.
Une matrice de sensibilité couvre les données personnelles des fiches clients
**et** des textes libres (téléphones/courriels masqués avant tout usage).

## 2. Analyse et modélisation dimensionnelle (lot 2)

Six processus, grains déclarés avant tout (ligne de commande, retour, avis,
réponse NPS, commande livrée, ticket), typologie additive/non additive stricte
(NPS et notes stockés en composantes), **constellation** de 3 magasins,
dimensions conformes partagées, **SCD2** sur le fournisseur du produit
(F03→F07 le 01/03/2025) et le segment de fidélité, **table de pont pondérée**
verbatim×thème (Σ poids = 1). Le DDL (`dwh/ddl_or.sql`, 19 tables, 40 FK) a été
exécuté et validé sur PostgreSQL 16 avant tout chargement.

## 3. Architecture et alimentation (lot 3)

Ingestion contrôlée par fichier (SHA-256 : la vente livrée deux fois le 15/01
n'entre qu'une fois ; fichier tickets vide du 14/01 bloqué avec alerte ; chute
de volume du 02/02 — 7 vs moyenne 18,3 — bloquée puis chargée sur forçage humain
tracé), bronze Parquet rejouable, dbt argent→or→sémantique (formats FR/EN,
codes article traduits, motifs harmonisés, déduplications, masquage), et
**publication atomique** : construction en schémas `_build`, bascule seulement
si les 26 tests passent. Rejeu complet d'une nuit : 271 fichiers ignorés,
totaux inchangés (idempotence prouvée par captures).

## 4. Cubes et diagnostic OLAP (lot 4)

En six opérations enchaînées : roll-up 5,24 %→6,77 % ; drill-down — seul le
petit électroménager décroche (4,64→8,62 %) ; les trois Vitalis en tête du
classement produits (21,4 %/21,3 %/11,2 %) ; dice SCD2 — F07 à 20,9 % contre
5–6 % ; pivot motif×mois — les retours défectueux quintuplent en mars 2025 ;
drill-through — 1 603 unités défectueuses, 7 489 vendues non retournées.
Drill-across : SahelLog à 70,9 % à temps dans le Sud au S2 (4,7 % de colis
endommagés), NPS Sud 32,6→21,2, NPS des commandes Vitalis F07 = 17,5.
Décomposition : la gamme Vitalis explique **63,9 %** de la hausse des retours.
Catalogue de 14 analyses SQL (ROLLUP/CUBE/GROUPING SETS/LAG/RANK) + équivalents MDX/DAX.

## 5. Restitution et pilotage (lot 5)

Couche sémantique à définitions uniques (les cartes des tableaux de bord, les
cubes et l'assistant lisent les mêmes vues `semantique.v_*`, mêmes chiffres).
Trois tableaux de bord par niveau de décision (stratégique : 7 cartes avec
cible/seuil/statut et test des 30 secondes ; tactique ; opérationnel avec
bandeau de rupture de série tickets), rangés en Balanced Scorecard, sécurité
par région prouvée en connexions réelles (un responsable Sud ne lit que le Sud).

## 6. Intelligence artificielle (lots 6–7)

**Thèmes des verbatims** : TF-IDF mots+caractères à seuils calibrés, **F1 macro
0,92** (référence 0,86), API FastAPI à 13 ms médianes, thèmes écrits chaque nuit
dans le pont (82 594 lignes) ; dérive PSI détectée dès la semaine du nouvel
outil tickets (PSI 1,7–2,4, seuil 0,25). **Assistant/agent** : question →
requête sémantique JSON validée (catalogue fermé, aucun SQL du LLM) → outils
lecture seule → graphique à la volée → synthèse **contrôlée** (chaque chiffre
sourcé, chaque citation résolue, droits vérifiés) → validation humaine.
Chaîne LLM hybride cloud gratuit (NVIDIA, ~1 s) → Ollama local → extractif,
avec routage du confidentiel vers le local uniquement. **Évaluation : 40/40**,
injections comprises (l'avis piégé AV129315 et le CR du 10/12/2025 sont signalés,
jamais exécutés ; l'audit F07 est invisible pour un responsable magasin).

## 7. Décision et limites

La note à la directrice générale (`rapport/note_dg.pdf`, 1 page) propose deux
options dans 1,5 MDH : **A** (1 499 100 DH : contrôle F07 + retour AtlasExpress
dans le Sud + échange proactif de 2 920 Blenders 800 Pro) ou **B** (1 500 000 DH
en misant sur le rappel et un plan de progrès SahelLog non garanti), avec suivi
mensuel sur les mêmes KPI. Limites : effets d'actions estimés par le catalogue ;
thèmes prédits (les verbatims illustrent, les chiffres viennent des faits) ;
la synthèse longue en local peut retomber sur le gabarit contrôlé (tracé).
Reproduction : `./reconstruire.sh` (8 min 15 depuis une base vide, vérifié) et
DAG Airflow exécuté en conteneur (5/5 tâches).

### Annexe — Scénarios de recette (captures/)
`log_historique`, `log_nuits(_suite)`, `log_forcer`, `log_publication(_lot4/_lot5/_lot6)`,
`olap_resultats`, `log_entrainement`, `api_tests`, `log_derive`, `agent_trace`,
`evaluation_40`, `log_tests_droits`, `log_bi_app`, `idem_avant/apres`, `log_reconstruction`.
