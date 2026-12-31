"""Lot 5 — Tests de droits : sécurité par région et moindre privilège (connexions réelles).

Usage : python tests/test_droits.py [> captures/log_tests_droits.txt]
Sortie non nulle si un contrôle échoue.
"""
import sys

import psycopg2

BASE = "host=localhost dbname=novadar"


def connect(user, password):
    return psycopg2.connect(f"{BASE} user={user} password={password}")


def main():
    echecs = []
    # 1) resp_sud lit sa vue régionale, uniquement des lignes Sud
    try:
        with connect("resp_sud", "sud") as c, c.cursor() as cur:
            cur.execute("select count(*), count(distinct region) from semantique.v_secure_livraison_sud")
            n, regions = cur.fetchone()
            print(f"resp_sud -> v_secure_livraison_sud : {n} lignes, régions distinctes={regions}")
            if n == 0 or regions != 1:
                echecs.append("resp_sud ne voit pas uniquement le Sud")
    except Exception as e:
        echecs.append(f"resp_sud lecture refusée à tort : {e}")
    # 2) resp_sud ne peut PAS lire la vue d'une autre région, ni la vue générale
    for vue in ("semantique.v_secure_livraison_nord", "semantique.v_kpi_livraison"):
        try:
            with connect("resp_sud", "sud") as c, c.cursor() as cur:
                cur.execute(f"select count(*) from {vue}")
                cur.fetchone()
            echecs.append(f"resp_sud a pu lire {vue} (devrait être refusé)")
            print(f"resp_sud -> {vue} : LU (échec attendu)")
        except psycopg2.errors.InsufficientPrivilege:
            print(f"resp_sud -> {vue} : refusé (OK)")
    # 3) bi_lecteur lit toute la couche sémantique (tableaux de bord)
    try:
        with connect("bi_lecteur", "bi") as c, c.cursor() as cur:
            cur.execute("select count(*) from semantique.v_kpi_retours")
            print(f"bi_lecteur -> v_kpi_retours : {cur.fetchone()[0]} lignes (OK)")
    except Exception as e:
        echecs.append(f"bi_lecteur refusé sur la sémantique : {e}")
    # 4) bi_lecteur ne lit ni l'argent ni l'or (moindre privilège)
    try:
        with connect("bi_lecteur", "bi") as c, c.cursor() as cur:
            cur.execute("select count(*) from \"or\".fait_vente")
            cur.fetchone()
        echecs.append("bi_lecteur a pu lire or.fait_vente (devrait être refusé)")
    except psycopg2.errors.InsufficientPrivilege:
        print("bi_lecteur -> or.fait_vente : refusé (OK)")

    print("DROITS:", "OK" if not echecs else f"ÉCHEC {echecs}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
