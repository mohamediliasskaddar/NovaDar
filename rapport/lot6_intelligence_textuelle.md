# Lot 6 — Intelligence textuelle en production

## 1. Comparaison des approches (3 000 avis annotés, test 600)

| Thème | n test | F1 référence (TF-IDF mots) | F1 retenue (mots+caractères, seuils calibrés) | Seuil |
|---|---|---|---|---|
| QUAL_PANNE | 28 | 0,91 | 0,91 | 0,70 |
| QUAL_FINITION | 37 | 0,93 | 0,93 | 0,50 |
| CONF_DESC | 37 | 0,96 | 0,96 | 0,65 |
| LIV_RETARD | 40 | 0,90 | 0,94 | 0,70 |
| LIV_ETAT | 20 | 0,70 | 0,79 | 0,80 |
| SAV_REPONSE | 40 | 0,94 | 0,95 | 0,65 |
| SAV_REMB | 13 | 0,42 | **0,88** | 0,85 |
| PRIX | 100 | 0,97 | 0,97 | 0,25 |
| POS_GENERAL | 373 | 0,98 | 0,98 | 0,30 |
| **F1 macro** | 600 | 0,86 | **0,92** | — |

L'approche retenue gagne surtout sur les thèmes rares (`SAV_REMB`, `LIV_ETAT`) —
comme dans les exemples de résultats — grâce aux n-grammes de caractères et aux
seuils calibrés par thème (validation croisée sur le train). La piste
plongements multilingues (sentence-transformers) n'a pas été retenue en solo :
les exemples de référence montrent que TF-IDF mots+caractères atteint déjà
l'objectif avec une empreinte très inférieure ; elle reste une extension possible.
**Polarité** : le classifieur texte seul plafonne à F1 macro **0,52** → pour les
avis, la polarité est la note ; le classifieur ne sert que sans note (cf. fiche du modèle).

## 2. Mise en service

- **Registre** : MLflow (store fichiers `ml/mlruns`, run vérifié par recherche :
  F1 macro retenue 0,923), artefact `ml/model.pkl` + `ml/resultats.json`.
- **API** (`api/main.py`, FastAPI conteneurisable, `api/Dockerfile`) :
  `/health`, `/predict` (thèmes + probabilités + **termes contributifs** + polarité).
  Test de charge (`captures/api_tests.txt`) : **médiane 13,4 ms pour un lot de 3
  textes** (cible < 200 ms), prédictions conformes aux exemples
  (panne + SAV_REPONSE ; LIV_RETARD + SAV_REMB ; PRIX + POS_GENERAL), masquage vérifié en entrée.
- **Scoring nocturne** (`ml/scorer.py`) : 73 696 verbatims lus (avis avec texte,
  tickets, NPS), **82 594 lignes** écrites dans `fait_theme_verbatim`
  (avis 38 814 / tickets 21 588 / NPS 22 192), poids = 1/nb thèmes retenus.
  Le scorer supprime les lignes d'annotation recouvertes (aucun verbatim en double
  version) et est intégré à `orchestrer.py` entre `dbt run` et `dbt test` :
  les thèmes survivent à la publication atomique (vérifié après republication).
- **Thèmes 2025 (avis négatifs pondérés)** désormais calculables par le pont :
  `QUAL_PANNE` 532,5 · `LIV_RETARD` 424,5 · `QUAL_FINITION` 266,8 · `SAV_REPONSE` 223,7 ·
  `CONF_DESC` 219,0 · `LIV_ETAT` 113,3 · `SAV_REMB` 67,2 — au plus à quelques unités des
  exemples de résultats (écarts de modèle), avec le même ordre et les mêmes causes dominantes.
  KPI-06 est alimenté : carte stratégique à **22,7 %** sur les 4 dernières semaines de données.

## 3. Erreurs d'annotation et fragilités

Le modèle repère **17 avis annotés très improbables** (`captures/annot_errors.csv`),
ex. « La couleur ne correspond pas du tout à la photo » annoté `POS_GENERAL`
(prédit `CONF_DESC` à 0,99). Ils sont à faire réviser par l'équipe qualité ;
le fichier source n'est jamais corrigé à la main. Les termes contributifs
(ex. « au bout » pour la panne) montrent aussi que le modèle peut s'appuyer sur
des formulations plutôt que sur des mots-clés métier — d'où leur exposition dans l'API.

## 4. Dérive (`ml/derive.py`, `captures/log_derive.txt`)

Fenêtre de surveillance sept. 2025 → févr. 2026, référence = tickets avant le 02/02/2026 :
- PSI hebdomadaire de la longueur des descriptions : **≤ 0,21 chaque semaine jusqu'à
  fin janvier 2026**, puis **1,79 / 1,71 / 1,80 / 2,35** les 4 semaines suivant le
  nouvel outil (seuil d'alerte 0,25 franchi dès la semaine du 02/02/2026) —
  le nouvel outil n'exporte plus que la première phrase. L'alerte est levée ;
  réentraîner/adapter/exiger l'export complet relève d'une décision humaine.
- PSI de la distribution des thèmes prédits fév. vs janv. 2026 : **0,111** (pas d'alerte).
- Limite d'équité documentée : les avis annotés proviennent tous du site ;
  EchoAvis (fév. 2026) n'a pas d'étiquettes de test — qualité surveillée par la dérive.

## 5. Acceptation du lot 6

- [x] **F1 macro 0,92 ≥ 0,85** sur le jeu de test (600 avis), comparaison des deux approches consignée.
- [x] API < 200 ms (médiane mesurée 13,4 ms / lot de 3 textes), modèle journalisé dans MLflow.
- [x] Dérive de février 2026 détectée et alertée (PSI > 1,7, seuil 0,25).
- [x] Thèmes écrits dans l'entrepôt et analysables par le pont (KPI-06 vivant, thèmes 2025 pondérés §2).
- [x] Fiche du modèle (`ml/model_card.md`) avec usages exclus explicites.

Prochaine étape : **lot 7** — assistant BI conversationnel et agent supervisé
(question → requête sémantique JSON → graphique à la volée → synthèse sourcée contrôlée).
