"""DAG nocturne NovaDar : ingestion contrôlée -> dbt (schémas _build) -> tests -> publication atomique.

Mêmes fonctions que orchestrer.py (chaîne locale équivalente, exécutée et testée au lot 3).
Ce DAG est lancé dans le service Airflow du docker-compose (profil active au lot 8) ;
en local sans Airflow, `python orchestrer.py YYYY-MM-DD` exécute la même chaîne.
"""
import sys
from datetime import datetime, timedelta

sys.path.insert(0, "/opt/projet")

from airflow import DAG  # noqa: E402
from airflow.operators.python import PythonOperator  # noqa: E402


def _charger(ds, **_):
    import datetime as dt
    from orchestrer import preparer_construction
    from ingestion.extraire import nuits

    jour = dt.date.fromisoformat(ds)
    res = nuits(jour, jour)
    bloques = [r for r in res if r["statut"] == "bloque"]
    if bloques:  # un contrôle bloquant arrête le DAG : rien n'est publié
        raise RuntimeError(f"ingestion bloquée: {[b['fichier'] for b in bloques]}")
    preparer_construction()


def _dbt(cmd):
    import os
    import subprocess
    env = {**os.environ, "NOVADAR_SCHEMA_SUFFIX": "_build",
           "DBT_PROFILES_DIR": "/opt/projet/dwh", "DBT_LOG_PATH": "/tmp/novadar-dbt-logs",
           "PATH": "/home/airflow/.local/bin:/usr/local/bin:/usr/bin:/bin"}
    r = subprocess.run(["dbt", *cmd, "--project-dir", "/opt/projet/dwh",
                        "--target-path", "/tmp/novadar-target"],
                       env=env, capture_output=True, text=True)
    print(r.stdout[-2000:], r.stderr[-2000:])
    if r.returncode != 0:
        raise RuntimeError(f"dbt {cmd} a échoué")


def _scorer(**_):
    import os
    import subprocess
    import sys
    if not os.path.exists("/opt/projet/ml/model.pkl"):
        print("ml/model.pkl absent : scoring sauté (lancer ml/entrainer.py)")
        return
    r = subprocess.run([sys.executable, "/opt/projet/ml/scorer.py",
                        "--schema-or", "or_build", "--schema-argent", "argent_build"],
                       capture_output=True, text=True)
    print(r.stdout[-1000:], r.stderr[-1000:])
    if r.returncode != 0:
        raise RuntimeError("scoring des verbatims échoué")


def _publier(ds, run_id, **_):
    import datetime as dt
    from orchestrer import publier

    publier(run_id, dt.date.fromisoformat(ds))


with DAG(
    dag_id="pipeline_nocturne_novadar",
    schedule="0 2 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=5)},
    tags=["novadar"],
) as dag:
    charger = PythonOperator(task_id="extraire_controler_preparer", python_callable=_charger)
    dbt_run = PythonOperator(task_id="dbt_run", python_callable=lambda **_: _dbt(["run"]))
    scorer = PythonOperator(task_id="scoring_verbatims", python_callable=_scorer)
    dbt_test = PythonOperator(task_id="dbt_test", python_callable=lambda **_: _dbt(["test"]))
    publier_t = PythonOperator(task_id="publier", python_callable=_publier)
    charger >> dbt_run >> scorer >> dbt_test >> publier_t
