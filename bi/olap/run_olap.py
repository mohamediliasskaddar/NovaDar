"""Lot 4 — Exécution du catalogue OLAP (bi/olap/a*.sql) et capture des résultats.

Chaque fichier est une ou plusieurs requêtes SELECT autonomes (séparées par ';').
Usage : python bi/olap/run_olap.py [> captures/olap_resultats.txt]
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import psycopg2  # noqa: E402
from ingestion.extraire import DSN  # noqa: E402


def requetes(sql):
    for bloc in sql.split(";\n"):
        bloc = bloc.strip()
        # retire les commentaires de lignes en tête de bloc
        lignes = [l for l in bloc.splitlines() if not l.strip().startswith("--")]
        q = "\n".join(lignes).strip().rstrip(";")
        if q.upper().startswith(("SELECT", "WITH")):
            yield q


def main():
    fichiers = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "a*.sql")))
    with psycopg2.connect(DSN) as c, c.cursor() as cur:
        for f in fichiers:
            print(f"\n===== {os.path.basename(f)}")
            for ligne in open(f, encoding="utf-8"):
                if ligne.strip().startswith("--"):
                    print(ligne.rstrip())
            for q in requetes(open(f, encoding="utf-8").read()):
                cur.execute(q)
                cols = [d.name for d in cur.description]
                print(" | ".join(cols))
                for row in cur.fetchall():
                    print(" | ".join("" if v is None else str(v) for v in row))
            c.commit()


if __name__ == "__main__":
    main()
