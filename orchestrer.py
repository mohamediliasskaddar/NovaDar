"""Lot 3 — Orchestration et publication atomique (même chaîne que le DAG Airflow du lot suivant).

1. (optionnel) ingestion de la nuit : extraire -> contrôler (bloque = rien n'est publié)
2. preparer_construction : schémas argent_build / or_build / semantique_build vides
3. dbt run + dbt test dans les schémas *_build (NOVADAR_SCHEMA_SUFFIX=_build)
4. publier : si et seulement si les tests passent, UNE transaction renomme les
   schémas publiés en *_old et les *_build en schémas publiés (bascule atomique).
   Un échec laisse la publication précédente intacte.

Usage : python orchestrer.py 2026-01-15        (une nuit : ingestion + dbt + publication)
        python orchestrer.py --sans-ingestion   (dbt seul, après un chargement bulk)
"""
import datetime as dt
import os
import shutil
import subprocess
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ingestion.extraire import DSN, init_audit, nuits  # noqa: E402
import psycopg2  # noqa: E402

COUCHES = ["argent", "or", "semantique"]
DBT = shutil.which("dbt") or os.path.join(".venv", "bin", "dbt")


def etape(nom, f):
    t = dt.datetime.now()
    print(f"[{t:%H:%M:%S}] ▶ {nom}", flush=True)
    ok = f()
    print(f"[{dt.datetime.now():%H:%M:%S}] {'✔' if ok else '✖'} {nom}", flush=True)
    return ok


def dbt(cmd):
    env = dict(os.environ, NOVADAR_SCHEMA_SUFFIX="_build", DBT_PROFILES_DIR="dwh",
               DO_NOT_TRACK="1", DBT_SEND_ANONYMOUS_USAGE_STATS="false")
    r = subprocess.run([DBT, *cmd, "--project-dir", "dwh"], env=env,
                       capture_output=True, text=True)
    sortie = (r.stdout + r.stderr).strip()
    if sortie:
        print("\n".join(sortie.splitlines()[-80:]))
    return r.returncode == 0


def preparer_construction():
    with psycopg2.connect(DSN) as c, c.cursor() as cur:
        init_audit(cur)
        for s in COUCHES:
            cur.execute(f'DROP SCHEMA IF EXISTS "{s}_build" CASCADE; CREATE SCHEMA "{s}_build"')
        c.commit()
    return True


def publier(id_execution, date_donnees=None):
    with psycopg2.connect(DSN) as c, c.cursor() as cur:
        cur.execute("SET lock_timeout = '30s'")
        for s in COUCHES:
            cur.execute(f'DROP SCHEMA IF EXISTS "{s}_old" CASCADE')
            cur.execute(f'ALTER SCHEMA "{s}" RENAME TO "{s}_old"')
            cur.execute(f'ALTER SCHEMA "{s}_build" RENAME TO "{s}"')
        cur.execute("GRANT USAGE ON SCHEMA semantique TO bi_lecteur, assistant_lecteur, "
                    "resp_sud, resp_nord, resp_centre, resp_fes_meknes, resp_oriental")
        cur.execute(
            "INSERT INTO audit.publication (date_donnees, id_execution, statut, message) "
            "VALUES (%s, %s, 'publiee', 'bascule atomique argent/or/semantique')",
            (date_donnees, id_execution))
    with psycopg2.connect(DSN) as c, c.cursor() as cur:
        for s in COUCHES:
            cur.execute(f'DROP SCHEMA IF EXISTS "{s}_old" CASCADE')
    return True


def refuser(id_execution, motif):
    with psycopg2.connect(DSN) as c, c.cursor() as cur:
        cur.execute("INSERT INTO audit.publication (id_execution, statut, message) VALUES (%s,'refusee',%s)",
                    (id_execution, motif))
        cur.execute("INSERT INTO audit.alertes (niveau, flux, message) VALUES ('critique','publication',%s)",
                    (motif,))
    print(f"Publication refusée : {motif}. La version publiée reste en place.")
    return False


def run(jour=None):
    id_execution = str(uuid.uuid4())
    if jour:
        def charger():
            res = nuits(jour, jour)
            return not any(r["statut"] == "bloque" for r in res)
        if not etape(f"ingestion de la nuit du {jour}", charger):
            return refuser(id_execution, f"contrôle bloquant à l'ingestion du {jour}")
    if not etape("preparer_construction", preparer_construction):
        return refuser(id_execution, "preparer_construction a échoué")
    if not etape("dbt run (schémas _build)", lambda: dbt(["run"])):
        return refuser(id_execution, "échec de dbt run")
    if os.path.exists("ml/model.pkl"):  # lot 6 : thèmes du classifieur dans le build, avant tests/publication
        def scorer_build():
            r = subprocess.run([sys.executable, "ml/scorer.py", "--schema-or", "or_build",
                                "--schema-argent", "argent_build"], capture_output=True, text=True)
            print((r.stdout + r.stderr).strip()[-500:])
            return r.returncode == 0
        if not etape("scoring des verbatims (lot 6)", scorer_build):
            return refuser(id_execution, "échec du scoring des verbatims")
    if not etape("dbt test", lambda: dbt(["test"])):
        return refuser(id_execution, "échec de dbt test")
    return etape("publier (bascule atomique)", lambda: publier(id_execution, jour))


if __name__ == "__main__":
    args = sys.argv[1:]
    jour = None
    if args and args[0] != "--sans-ingestion":
        jour = dt.date.fromisoformat(args[0])
    sys.exit(0 if run(jour) else 1)
