# Dossier d'architecture — NovaDar « Voix du Client »

## 1. Architecture de référence (figure 0.4 du cours, adaptée)

Sept couches empilées — chaque couche ne lit que la précédente — plus la bande transversale :

```
(0) Sources brutes        ERP/CRM/transporteurs/avis/tickets/NPS/documents (fichiers datés)
 │  ingestion contrôlée (SHA-256, volumes, forçages tracés)
(1) Zone de transit       Parquet datés rejouables + schéma raw (audit.etl_*)
 │  dbt argent (nettoyage, dédup, masquage, MDM, anomalies)
(2) Argent                stg_* (textes masqués avant tout usage aval)
 │  dbt or (SCD2, pont pondéré, constellation)
(3) Entrepôt (or)         dims conformes + 7 faits (3 magasins)
 │  dbt sémantique (définitions uniques)
(4) Sémantique / OLAP     v_kpi_* + mv_* matérialisées — catalogue fermé des mesures
 │  (seule porte de lecture de la BI et de l'assistant)
(5) Intelligence textuelle classifieur → fait_theme_verbatim → retour en (3) via le pont
 │
(6) Assistant / agent     requête sémantique JSON → outils lecture seule → graphique + synthèse contrôlée
Bande transversale : gouvernance (rôles, dictionnaire, sensibilité) · qualité (tests dbt + contrôles d'ingestion,
table d'anomalies, alertes) · exploitation (journaux etl/publication/agent, publication atomique) ·
sécurité (moindre privilège par rôle et par région, masquage avant indexation/LLM, confidentiel = local uniquement)
Boucle de pilotage : l'effet des actions se mesure avec les mêmes KPI de la couche (4).
```

## 2. Architecture BI en cinq couches

1. **Sources** (fichiers datés, jamais corrigés à la main) →
2. **Intégration** (`ingestion/extraire.py` : contrôles SHA-256/volume/vide, bronze Parquet, `raw`) →
3. **Entrepôt** (constellation `or` construite en schémas `_build`, bascule atomique si tests verts) →
4. **Modèle analytique** (vues `semantique.v_*` : chaque mesure définie une fois, hiérarchies des dimensions conformes, sécurité par région) →
5. **Restitution** (application Streamlit `bi/app.py` en rôle `bi_lecteur` ; l'assistant lit le même catalogue en `assistant_lecteur`).

## 3. Flux de données nocturne

`extraire → contrôler → bronze+raw → dbt (argent→or→sémantique, schémas _build) → scorer (thèmes) → dbt test → publier (bascule atomique)`.
Exécuté par `orchestrer.py` en local et par le DAG Airflow `pipeline_nocturne_novadar` en conteneur
(run `lot8_test3` : 5/5 tâches en succès, publication comprise). Un blocage d'ingestion
ou un test rouge refuse la publication et laisse la version précédente en place.

## 4. Flux d'une question à l'assistant

`Question (masquée) → LLM (Groq→NVIDIA→Ollama→extractif) → JSON sémantique validé (catalogue fermé) →
interroger_kpi (SQL compilé par le code) → generer_graphique (règles) → [pourquoi: decomposer_ecart,
rechercher_verbatims masqués, rechercher_documents filtrés par droits, chiffrer_action] →
synthèse (LLM sous routage sensible, sinon gabarit) → contrôleur (chiffres sourcés, citations résolues, droits) →
statut à_valider → validation humaine journalisée`. Le LLM n'écrit jamais de SQL et ne calcule aucun chiffre.

## 5. Services et déploiement (Ubuntu + Docker)

| Service | Image / build | Port hôte | Rôle | Profile |
|---|---|---|---|---|
| `postgres` | `pgvector/pgvector:pg16` | 5432 | Entrepôt + thèmes + FTS/pgvector | toujours |
| `api-score` | build `api/Dockerfile` | **8001** (8000 occupé sur le poste) | Classifieur FastAPI `/health`, `/predict` | `lot8` |
| `assistant` | build `assistant/Dockerfile` | 8501 | Streamlit : 3 TDB + assistant | `lot8` |
| `airflow` | `apache/airflow:2.10.4-python3.11` (standalone) | 8080 | DAG nocturne | `lot8` |
| LLM | cloud Groq/NVIDIA (API) + Ollama **de l'hôte** | 11434 (hôte) | Interprétation/synthèse (repli local) | — |

Reconstruction complète testée : `./reconstruire.sh` (base vide → ingestion, incidents,
publication, OLAP, évaluation) en **8 min 15** sur ce poste ; DAG Airflow relancé avec succès par-dessus.

## 6. Choix techniques justifiés

| Choix | Retenu | Alternative écartée / pourquoi |
|---|---|---|
| Moteur | PostgreSQL 16 + pgvector unique | Un seul système de droits pour entrepôt, thèmes, FTS et plongements |
| Bronze | Parquet datés locaux | MinIO : administration disproportionnée en solo pour 91 Mo |
| ELT | dbt Core (argent/or/sémantique, snapshots, tests) | SQL/Python libre : perte des tests et du lignage dbt docs |
| Orchestration | `orchestrer.py` local éprouvé + DAG Airflow aligné, exécuté en conteneur | Airflow seul d'emblée : le corrigé montre le risque d'un DAG jamais exécuté |
| OLAP | **ROLAP** PostgreSQL + vues matérialisées `mv_*` | MOLAP (mode Import) : copie à resynchroniser sans bénéfice à cette volumétrie |
| Restitution | Streamlit + Plotly (précédent du projet corrigé) | Superset/Metabase : les mêmes vues `v_*` s'y brancheraient sans changer les définitions ; l'app unique évite une double surface en solo |
| Textes | TF-IDF mots+caractères, seuils calibrés (F1 0,92) | Plongements multilingues : gain non démontré ici face au coût (empreinte) ; piste notée en extension |
| LLM | Hybride cloud gratuit (NVIDIA vérifié, ~1 s) → Ollama local → extractif | Local seul : latences de synthèse ; cloud seul : pas de repli ni de confidentiel |
| Agent | Boucle maison ≤ 8 étapes, outils typés, journal d'audit | Framework libre : surface inutile face aux 6 outils imposés et au contrôleur |
| RAG | FTS PostgreSQL + filtres (fonctionnel FTS), documents filtrés par droits | Base vectorielle dédiée : 11 documents, le filtrage par droits prime sur le classement sémantique |

## 7. Sécurité et gouvernance appliquées

Moindre privilège (rôles `bi_lecteur`, `assistant_lecteur`, `resp_<region>` testés en
connexions réelles) ; masquage téléphone/courriel **avant** indexation et avant tout
appel LLM ; documents confidentiels jamais vers le cloud (routage local tracé) ;
consignes piégées dans les textes signalées et traitées comme des données ;
aucune clé API hors `.env` gitignoré ; chaque exécution d'agent journalisée.
Limite assumée : les tables dbt ne portent pas de contraintes PK/FK physiques
(unicité garantie par tests dbt ; le DDL de conception du lot 2 les spécifie).
