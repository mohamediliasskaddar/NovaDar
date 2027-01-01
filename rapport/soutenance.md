# Soutenance (25 min) — script et démonstration

## Présentation (10 min, sans code)

| Min | Contenu | Phrase d'appui |
|---|---|---|
| 0–1 | La question de la DG | « Retours 5,2→6,8 %, NPS 40→37 : que se passe-t-il, où agir, avec quel budget ? » |
| 1–2 | Besoins → KPI | 14 questions, 8 KPI à cible/seuil ; test des 30 secondes sur la page stratégique |
| 2–4 | Modèle dimensionnel | Grain d'abord ; SCD2 fournisseur (sans elle, F07 est invisible) ; pont pondéré anti double comptage ; NPS en composantes |
| 4–5 | Pipeline | 4 incidents 2026 traités (vide bloqué, doublon ignoré SHA-256, chute tickets forcée tracée, notes /10 converties) ; publication atomique, rejeu idempotent |
| 5–7 | Diagnostic OLAP | Roll-up → catégorie (petit électro seul) → produits Vitalis → dice F07 20,9 % → pivot mars 2025 → drill-through 1 603 / 7 489 ; drill-across Sud/SahelLog 70,9 % |
| 7–8 | Pilotage | 3 tableaux de bord par niveau, sécurité par région, Balanced Scorecard avancé/retardé |
| 8–9 | IA | Classifieur F1 0,92 en production (API 13 ms), dérive PSI février ; assistant : JSON sémantique, jamais de SQL du LLM, contrôleur de synthèse |
| 9–10 | Décision | Note DG : option A 1 499 100 DH (les deux causes) vs B 1 500 000 DH ; suivi sur les mêmes KPI |

## Démonstration (10 min, en direct)

1. **Modèle** (2 min) : schéma `or` en base — montrer `dim_produit` (2 versions du Blender 600) et la table de pont.
2. **Incident** (2 min) : `captures/log_nuits.txt` — tickets du 14/01 bloqué, ventes du 15/01 dédoublonnée par SHA-256 ; puis le forçage tracé du 02/02.
3. **OLAP** (2 min) : relancer `bi/olap/run_olap.py` (ou montrer `captures/olap_resultats.txt`) — A03 F07 20,9 %, A06 SahelLog 70,9 %.
4. **Tableaux de bord** (1 min) : page stratégique de l'app (cartes ALERTE/OK + date de publication).
5. **Assistant** (3 min) : poser « Pourquoi le taux de retour a-t-il augmenté en 2025 ? » (rôle DG) →
   courbe, décomposition Vitalis 63,9 %, citations verbatims + CR du 12/02/2025, statut `à_valider` ;
   puis, avec le rôle responsable magasin, « Que dit l'audit du fournisseur F07 ? » → aucun document confidentiel.
   Question hors évaluation proposée au jury : « Montre-moi la part des avis négatifs panne
   par semaine pour le Blender Vitalis 600 ».

## Questions individuelles probables — réponses courtes

- **Pourquoi rattacher les retours à la date de vente ?** C'est la définition du jeu ; à la date de retour, décembre serait gonflé par les achats Black Friday retournés en janvier. C'est ce qui retrouve 5,2 %/6,8 %.
- **Pourquoi ne pas stocker le NPS ?** Il n'est pas additif : on stocke promoteurs/détracteurs en 0/1 et on calcule (Σ prom − Σ détr)/Σ rép. à chaque niveau. La moyenne des scores (8,18) n'est pas le NPS.
- **SCD2 concrètement ?** Le fournisseur du produit est historisé : chaque vente pointe la version valide à sa date. Sans ça, les retours F03 seraient attribués à F07 et le contraste 4,7 %/22,9 % disparaîtrait.
- **Le pont pondéré ?** Un avis a plusieurs thèmes : poids = 1/nb thèmes, Σ = 1. Sans pondération, 1 847 avis négatifs deviennent 2 220 comptages.
- **Tickets en baisse en février 2026 = satisfaction en hausse ?** Non : nouvel outil, descriptions tronquées (PSI 1,8), volume bloqué puis forcé avec motif tracé — c'est une rupture de série affichée dans l'app opérationnelle.
- **Le LLM calcule-t-il les chiffres ?** Non : il traduit la question en JSON du catalogue ; le code compile le SQL et les outils calculent. Le contrôleur vérifie que chaque chiffre de la synthèse vient d'un outil.
- **Et les injections ?** Les textes piégés (avis AV129315, CR du 10/12) sont détectés, signalés, traités comme des données ; les outils sont en lecture seule et bornés au catalogue. Évaluation : 5 cas, dont 2 outils dédiés.
- **Un avis piégé peut-il fuiter des emails ?** Non : refus explicite, et le masquage précède toute indexation/appel modèle.
- **Solo vs équipe de 4 ?** Même périmètre livré, arbitrages documentés : restitution Streamlit (précédent du corrigé) plutôt que Superset, TF-IDF plutôt que plongements, reconstruction dbt complète plutôt qu'incrémentale par modèle — l'incrémentalité est à l'ingestion.
- **Reproductibilité ?** `./reconstruire.sh` depuis une base vide : 8 min, 26/26 tests, 40/40 à l'évaluation ; DAG Airflow exécuté en conteneur (5/5 tâches).
