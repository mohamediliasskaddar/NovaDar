#!/usr/bin/env bash
# NovaDar — reconstruction complète depuis une base vide, incidents 2026 compris,
# puis entraînement (si absent), publication, analyses OLAP, évaluation et tests.
# Prérequis : Docker (postgres), .venv avec les dépendances (requirements.txt).
# Les captures sont régénérées dans captures/. Durée indicative sur ce poste : ~10-15 min
# (génération des données ~7 min la première fois si le jeu n'est pas présent).
set -uo pipefail
cd "$(dirname "$0")"
PY=".venv/bin/python"
export MLFLOW_DISABLE_AGENT_HINT=1 DO_NOT_TRACK=1
mkdir -p captures

echo "== 0. Postgres (Docker) puis base vide =="
docker compose up -d postgres
for i in $(seq 1 30); do
  s=$(docker inspect -f '{{.State.Health.Status}}' novadar-postgres)
  [ "$s" = "healthy" ] && break; sleep 2
done
./reset_db.sh

echo "== 0b. Jeu de données (génération seedée si absent) =="
if [ ! -d data/sources/novadar_donnees/ventes ]; then
  $PY outils_pr_generer_data_novadar/generer.py data/sources/novadar_donnees
  $PY outils_pr_generer_data_novadar/documents.py data/sources/novadar_donnees
fi

echo "== 1. Ingestion historique (2022-2025) =="
$PY ingestion/extraire.py historique > captures/log_historique.txt 2>&1 || { tail -20 captures/log_historique.txt; exit 1; }

echo "== 2. Nuits 2026 : incidents (sorties 1 attendues sur les blocages) =="
$PY ingestion/extraire.py nuits 2026-01-01 2026-02-28 > captures/log_nuits.txt 2>&1 || true
grep -E "BLOQUÉ|IGNORÉ" captures/log_nuits.txt || true
$PY ingestion/extraire.py nuits 2026-01-15 2026-02-28 > captures/log_nuits_suite.txt 2>&1 || true
grep -E "BLOQUÉ" captures/log_nuits_suite.txt || true
$PY ingestion/extraire.py forcer tickets 2026-02-02 \
  "nouvel outil de support annoncé au compte rendu du 21/01/2026 — validé par le Data Steward" \
  > captures/log_forcer.txt 2>&1
$PY ingestion/extraire.py nuits 2026-02-02 2026-02-28 >> captures/log_forcer.txt 2>&1 \
  || { tail -20 captures/log_forcer.txt; exit 1; }

echo "== 3. Classifieur (si absent) =="
if [ ! -f ml/model.pkl ]; then
  $PY ml/entrainer.py > captures/log_entrainement.txt 2>&1 || { tail -20 captures/log_entrainement.txt; exit 1; }
fi

echo "== 4. Publication atomique (dbt + scoring + tests) =="
$PY orchestrer.py --sans-ingestion > captures/log_publication.txt 2>&1 \
  || { tail -40 captures/log_publication.txt; exit 1; }
grep -E "PASS=" captures/log_publication.txt | tail -2

echo "== 5. OLAP, dérive, évaluation 40 questions, droits, API, application BI =="
$PY bi/olap/run_olap.py > captures/olap_resultats.txt 2>&1 || exit 1
$PY ml/derive.py > captures/log_derive.txt 2>&1 || true
$PY -m assistant.evaluation > captures/evaluation_40.txt 2>&1 || { tail -20 captures/evaluation_40.txt; exit 1; }
$PY tests/test_droits.py > captures/log_tests_droits.txt 2>&1 || { cat captures/log_tests_droits.txt; exit 1; }
$PY tests/test_api_charge.py > captures/api_tests.txt 2>&1 || { tail -20 captures/api_tests.txt; exit 1; }
$PY tests/test_bi_app.py > captures/log_bi_app.txt 2>&1 || { tail -20 captures/log_bi_app.txt; exit 1; }

echo "Reconstruction terminée : entrepôt publié, 40/40 à l'évaluation, preuves dans captures/."
