# Fiche du modèle — classifieur de thèmes NovaDar (lot 6)

- **Version** : `v1-tfidf-mc-seuils-calibres` (artefact `ml/model.pkl`, run MLflow `file:ml/mlruns`)
- **Tâche** : multi-label sur 9 thèmes (`QUAL_PANNE`, `QUAL_FINITION`, `CONF_DESC`,
  `LIV_RETARD`, `LIV_ETAT`, `SAV_REPONSE`, `SAV_REMB`, `PRIX`, `POS_GENERAL`) pour
  chaque verbatim (avis, tickets, verbatims NPS), textes **masqués** avant prédiction.
- **Modèle retenu** : TF-IDF mots (1–2 g) + caractères (3–5 g), régression logistique
  one-vs-rest (équilibrée), **seuil par thème calibré** en validation croisée sur le train.
- **Données d'entraînement** : 3 000 avis annotés par l'équipe qualité
  (train 2 400 / test 600, `avis_annotes_qualite.csv`). Aucune donnée personnelle
  (masquage préalable) ; les annotations ne contiennent que des avis du **site**
  antérieurs à 2025 (voir limites).

## Performance mesurée (jeu de test, `ml/resultats.json`)

| Thème | n test | F1 TF-IDF référence | F1 retenue | Seuil retenu |
|---|---|---|---|---|
| QUAL_PANNE | 28 | 0,91 | 0,91 | 0,70 |
| QUAL_FINITION | 37 | 0,93 | 0,93 | 0,50 |
| CONF_DESC | 37 | 0,96 | 0,96 | 0,65 |
| LIV_RETARD | 40 | 0,90 | 0,94 | 0,70 |
| LIV_ETAT | 20 | 0,70 | 0,79 | 0,80 |
| SAV_REPONSE | 40 | 0,94 | 0,95 | 0,65 |
| SAV_REMB | 13 | 0,42 | 0,88 | 0,85 |
| PRIX | 100 | 0,97 | 0,97 | 0,25 |
| POS_GENERAL | 373 | 0,98 | 0,98 | 0,30 |
| **F1 macro** | 600 | **0,86** | **0,92** | — |

## Polarité

Un classifieur de polarité entraîné sur les textes seuls n'atteint que **F1 macro 0,52**
(les notes intermédiaires accompagnent souvent des textes tranchés).
**Décision** : pour les avis, la polarité est la **note** (≤ 2 négatif) ; le
classifieur de polarité ne sert que pour les verbatims sans note (tickets/NPS
via leur note SAT/score quand elle existe).

## Limites connues

- **Source EchoAvis non mesurée** : les avis annotés proviennent tous du site ;
  la qualité sur EchoAvis (dès fév. 2026, notes /10 converties) n'est pas
  évaluée sur étiquettes — surveillée via la dérive (PSI) et les distributions scorées.
- **Termes contributifs** : l'API expose les termes les plus contributifs par thème
  (ex. « au bout » pour `QUAL_PANNE`) — utile pour repérer les fragilités
  (le modèle peut s'appuyer sur une tournure plutôt que sur le mot-clé métier).
- **Erreurs d'annotation** : 17 avis du train dont l'étiquette annotée est très
  improbable sous le modèle (`captures/annot_errors.csv`), ex. « La couleur ne
  correspond pas du tout à la photo » annoté `POS_GENERAL`. À faire réviser par
  l'équipe qualité — jamais corrigés dans le fichier source.
- **Dérive** : PSI hebdomadaire sur la longueur des tickets (alerte > 0,25).
  Fait déclenché : semaine du 02/02/2026, PSI 1,7–2,4 (nouvel outil, descriptions
  tronquées). Décision humaine requise : réentraîner, adapter ou exiger l'export complet.

## Usages exclus

- Évaluer individuellement un conseiller du service client à partir des thèmes prédits.
- Sanctionner (ou créditer) un fournisseur, un transporteur ou un magasin sur la
  seule base des prédictions, sans revue humaine et sans les chiffres de l'entrepôt.
- Toute décision automatisée visant un client (refus, relance ciblée nominative).
- Envoyer un verbatim non masqué à un service externe (local ou cloud) :
  le masquage précède toute indexation et tout appel modèle.

## Reproduction

```bash
.venv/bin/python ml/entrainer.py            # entraîne, journalise MLflow, écrit ml/model.pkl + ml/resultats.json
.venv/bin/python tests/test_api_charge.py   # API < 200 ms, prédictions de contrôle
.venv/bin/python ml/scorer.py               # écrit les thèmes dans or.fait_theme_verbatim
.venv/bin/python ml/derive.py               # rapport de dérive PSI
```
