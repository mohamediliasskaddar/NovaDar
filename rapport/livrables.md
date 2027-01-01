# Index des livrables (sujet §8) — où trouver chaque pièce

| Livrable du sujet | Fichier(s) | État |
|---|---|---|
| Dossier besoins & gouvernance (6–8 p.) | `rapport/lot1_besoins_gouvernance.md` | ✅ |
| Dossier analyse & modélisation (10–12 p.) | `rapport/lot2_modelisation_dimensionnelle.md` + `dwh/ddl_or.sql` | ✅ |
| Dossier d'architecture (6–8 p.) | `rapport/architecture.md` (+ `docs/02` local) | ✅ |
| Dépôt de code | `ingestion/ dwh/ bi/olap/ ml/ api/ assistant/ airflow/ tests/`, `docker-compose.yml`, `reconstruire.sh`, `README.md` | ✅ |
| Catalogue d'analyses OLAP (PDF + SQL) | `bi/olap/a01…a14.sql`, `bi/olap/run_olap.py`, `captures/olap_resultats.txt`, diagnostic dans `rapport/lot4_cubes_olap.md` | ✅ |
| Tableaux de bord | `bi/app.py` (3 pages + fiches KPI, Streamlit) ; exports = captures `captures/log_bi_app.txt` (rendu testé) | ✅ |
| Note à la directrice générale (1 p.) | `rapport/note_dg.pdf` (+ `.md`) | ✅ |
| Volet IA | `ml/model_card.md`, `captures/log_derive.txt`, `captures/evaluation_40.txt/json`, `captures/agent_trace.json` (trace complète d'une exécution), `rapport/lot6…md`, `rapport/lot7…md` | ✅ |
| Rapport de solution (≤ 15 p.) | `rapport/rapport_solution.md` | ✅ |
| Rapport technique (≤ 15 p.) | `rapport/rapport_technique.md` | ✅ |
| Soutenance | `rapport/soutenance.md` (script 10 min + démo + Q&R) | ✅ |
| Rapports détaillés par lot | `rapport/lot1…lot7_*.md` | ✅ |

Reconstruction complète vérifiée : `./reconstruire.sh` (8 min 15 depuis base vide) et
run Airflow `lot8_test3` (5/5 tâches) — voir `captures/log_reconstruction.txt`.
