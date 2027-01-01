# Rapport technique — NovaDar, Voix du Client

## 1. Démarche et environnement

Développement solo sur Ubuntu, Docker Compose (PostgreSQL 16 pgvector toujours ;
profils `lot8` : API classifieur 8001, application Streamlit 8501, Airflow 8080 —
le port 8000 du poste hôte étant occupé par un autre service). Python 3.12 en
`.venv` local ; les conteneurs utilisent des images slim épinglées dans leurs
Dockerfiles. Le projet de référence du professeur (`inspire/`, corrigé
« Université intelligente ») a été analysé (code, rapports, `git log` de ses 9
commits) puis son `.git` supprimé avant initialisation du dépôt NovaDar :
patterns transposés (arborescence, publication atomique bleu/vert, clés SCD2
stables, ingestion contrôlée, rôles à moindre privilège, évaluation écrite avant
corrections), jamais le code métier.

## 2. Profilage et ingestion (`ingestion/extraire.py`, `profiler.py`)

468 fichiers sources (~877 k lignes brutes) profilés avant tout modèle
(fichier vide du 14/01, doublon `(1)` du 15/01, échelle 10, 700 doublons
clients, 3 documents confidentiels). L'ingestion écrit un Parquet bronze par
fichier, charge `raw.*` en texte, journalise chaque fichier (`audit.etl_journal`),
bloque les anomalies (vide, volume < 50 % de la moyenne 30 chargements) avec
alerte, ignore les doublons SHA-256, et ne fait avancer le repère qu'après succès.
Le forçage humain (`forcer`) est tracé avec motif et débloque le flux à partir
d'une date. Correction notable en cours de route : les alias du nouvel outil
tickets (`code_motif→categorie`) ne doivent s'appliquer qu'aux tickets —
appliqués partout, ils avaient renommé la colonne du référentiel des motifs.

## 3. Transformations et modèle physique (dbt)

`dwh/` : sources `raw`, 11 modèles argent (staging, MDM clients, anomalies),
16 modèles or (8 dimensions + 7 faits + pont, DDL de conception dans
`dwh/ddl_or.sql`), 21 vues/matérialisées sémantiques. Points de vigilance
historisés : clés SCD2 stables par empreinte `(naturel|début)` et rattachement
à la version valide à la date du fait ; masquage regex appliqué **en argent**
(test dbt « aucun téléphone ») ; déduplications par fenêtre sur clés métier ;
harmonisation des motifs (16 libellés → 5 codes) et des catégories tickets
(16 variantes → 6 codes, établie par profilage). Limite assumée : les tables
dbt ne portent pas de PK/FK physiques (garanties par tests d'unicité) ;
la reconstruction dbt est complète à chaque publication (16 s–3 min selon le
modèle — `fait_satisfaction_produit_mois` à sous-requêtes corrélées est le plus
lent, ~2 min), l'incrémentalité étant portée par l'ingestion par fichier.

## 4. Orchestration, publication et tests (`orchestrer.py`, DAG Airflow)

Chaîne : ingestion de la nuit (bloquante) → schémas `*_build` → `dbt run` →
scoring des verbatims (si modèle présent) → `dbt test` (26 tests : unicité,
bornes, repères 2024/2025, SCD2 Blender, masquage, pondération du pont) →
bascule atomique en une transaction + `audit.publication`, ou refus tracé.
Vérifié en conteneur Airflow standalone : import du DAG sans erreur, run
`lot8_test3` 5/5 tâches en succès. Deux bugs d'exécution réelle corrigés au
passage : `git` non exécutable dans le conteneur Airflow (lookup de version
désormais tolérant), et écritures dbt refusées sur le volume monté
(`--target-path`/logs déportés vers `/tmp` dans le DAG).

## 5. OLAP et restitution

`bi/olap/a01…a14.sql` exécutés par `run_olap.py` (capture complète) :
ROLLUP/CUBE/GROUPING SETS, fonctions de fenêtre LAG/RANK, pivot par FILTER,
drill-through et drill-across conformes aux repères au dixième près.
Piège documenté : les retours multi-lignes par ligne de vente imposent une
pré-agrégation (`r_agg`) avant jointure, sans quoi les unités vendues doublonnent.
Restitution Streamlit (`bi/app.py`) lue en `bi_lecteur` sur la seule sémantique ;
rendu testé par AppTest (4 pages sans exception) ; sécurité régionale par vues
filtrées + rôles dédiés, testée en connexions réelles (`tests/test_droits.py`).

## 6. Modèle de risque… de thèmes, et MLOps (lot 6)

`ml/entrainer.py` : comparaison TF-IDF référence (F1 0,86) vs mots+caractères
à seuils calibrés par validation croisée (F1 0,92) ; polarité texte seul 0,52
→ polarité = note pour les avis. Journalisation MLflow (store fichiers MLflow
3.x, run retrouvé par recherche), artefact versionné, API FastAPI
(`api/main.py`, médiane 13,4 ms pour un lot de 3 textes, termes contributifs
par contribution coefficient×TF-IDF). `ml/scorer.py` écrit le pont chaque nuit
(73 696 verbatims, 82 594 lignes thèmes) et supprime les annotations recouvertes.
`ml/derive.py` : PSI par déciles sur la longueur des tickets (alerte > 0,25 —
franchi à 1,7–2,4 dès le 02/02/2026) et PSI des thèmes (0,111).

## 7. Assistant et agent (lot 7)

`assistant/llm.py` (chaîne Groq→NVIDIA→Ollama→extractif, timeouts, routage
sensible), `catalogue.py` (13 mesures fermées, droits par rôle),
`outils.py` (compilateur SQL lecture seule, décomposition volume/taux,
recherche verbatims FTS masqués, documents filtrés avant recherche,
chiffrage d'actions), `agent.py` (boucle ≤ 8 étapes journalisées dans
`audit.journal_agent`, synthèse LLM validée par contrôleur sinon gabarit,
statut `à_valider`). Bugs réels corrigés en exécution : syntaxe tsquery
(opérandes découpés), `Decimal` non collectés par le contrôleur (nombres
signés et nombres dans les chaînes d'observations), colonne `annee` absente
de la vue thèmes, alias ambigu `id_verbatim`, chemin du modèle résolu depuis
le fichier du scorer (cwd Airflow). Latences mesurées : interprétation NVIDIA
~1 s ; synthèse locale CPU ~5 tokens/s (une synthèse longue confidentielle
dépasse le timeout de 180 s → gabarit, tracé).

## 8. Sécurité et validation

Masquage avant indexation et avant tout LLM ; confidentiel jamais vers le cloud
(service Airflow : documents exclus par rôle) ; rôles PostgreSQL à moindre
privilège testés (refus effectifs) ; consignes piégées (avis AV129315, CR du
10/12/2025) détectées par motif et traitées comme données ; clés API uniquement
en `.env` gitignoré (contrôle de fuite effectué sur les fichiers versionnés).
Batterie complète rejouée par `./reconstruire.sh` depuis une base vide
(8 min 15, exit 0) : historique, incidents, publication 26/26 tests, OLAP,
dérive, évaluation 40/40, droits, API, application.

## 9. Difficultés et limites

- Le jeu de données fourni n'était pas dans le workspace : régénéré depuis le
  générateur seedé du professeur, repères identiques au fichier de référence.
- `fait_satisfaction_produit_mois` domine le temps de reconstruction (sous-requêtes
  corrélées) : optimisation en agrégats jointifs possible, non prioritaire en solo.
- Évaluation équité du classifieur : les avis annotés sont tous « site » ;
  EchoAvis n'est surveillé que par la dérive (documenté dans la fiche du modèle).
- Synthèse LLM locale : latence CPU élevée sur contextes longs → repli gabarit tracé.
- Groq : aucune clé fournie à ce jour ; maillon sauté, chaîne prouvée sur NVIDIA + Ollama.
