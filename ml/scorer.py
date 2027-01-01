"""Lot 6 — Scoring nocturne : classe les nouveaux verbatims et écrit fait_theme_verbatim.

Lit les textes masqués argent (avis avec texte, tickets, verbatims NPS), prédit
les thèmes (seuils calibrés du modèle ml/model.pkl), et remplace dans
{or}.fait_theme_verbatim les lignes de la version courante du modèle
(suppression + insertion en une transaction : rejeu idempotent).
Poids du pont = 1 / nombre de thèmes retenus (Σ = 1 par verbatim classé).

Usage : python ml/scorer.py [--schema-or or] [--schema-argent argent]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import joblib  # noqa: E402
import numpy as np  # noqa: E402
import psycopg2  # noqa: E402
from ingestion.extraire import DSN  # noqa: E402

def _chemin_modele():
    p = os.environ.get("NOVADAR_MODEL", "ml/model.pkl")
    if os.path.isabs(p) or os.path.exists(p):
        return p
    racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(racine, p)


ART = joblib.load(_chemin_modele())
PIPE, THEMES, SEUILS, VERSION = ART["pipeline"], ART["themes"], ART["seuils"], ART["version"]


def _probas(X):
    p = PIPE.predict_proba(X)
    if isinstance(p, list):
        return np.column_stack([a[:, 1] if a.shape[1] > 1 else a[:, 0] for a in p])
    return p


def _batim(cur, schema_or, schema_argent):
    cur.execute(f"""
        SELECT 'avis', a.id_avis, a.texte_masque, a.date_avis, f.id_produit_dim
        FROM "{schema_argent}".stg_avis a
        JOIN "{schema_or}".fait_avis f USING (id_avis)
        WHERE a.a_texte = 1
        UNION ALL
        SELECT 'ticket', t.id_ticket, t.description_masquee, t.ouvert_le::date, pv.id_produit_dim
        FROM "{schema_argent}".stg_tickets t
        LEFT JOIN (
            SELECT id_commande, min(id_produit_dim) AS id_produit_dim
            FROM "{schema_or}".fait_vente GROUP BY id_commande
            HAVING count(distinct id_produit_dim) = 1
        ) pv USING (id_commande)
        WHERE t.description_masquee <> ''
        UNION ALL
        SELECT 'nps', n.id_reponse, n.verbatim_masque, n.date_reponse, pv.id_produit_dim
        FROM "{schema_argent}".stg_nps n
        LEFT JOIN (
            SELECT id_commande, min(id_produit_dim) AS id_produit_dim
            FROM "{schema_or}".fait_vente GROUP BY id_commande
            HAVING count(distinct id_produit_dim) = 1
        ) pv USING (id_commande)
        WHERE n.verbatim_masque <> ''
    """)
    return cur.fetchall()


def scorer(schema_or="or", schema_argent="argent"):
    with psycopg2.connect(DSN) as c, c.cursor() as cur:
        verbatims = _batim(cur, schema_or, schema_argent)
        cur.execute(f"""
            SELECT code_theme, id_theme FROM "{schema_or}".dim_theme
        """)
        ids_themes = dict(cur.fetchall())
        lignes = []
        for debut in range(0, len(verbatims), 2000):
            bloc = verbatims[debut:debut + 2000]
            probas = _probas([v[2] for v in bloc])
            for v, p in zip(bloc, probas):
                retenus = [(j, float(p[j])) for j in range(len(THEMES)) if p[j] >= SEUILS[j]]
                if not retenus:
                    continue
                poids = 1.0 / len(retenus)
                for j, proba in retenus:
                    lignes.append((v[0], v[1], ids_themes.get(THEMES[j], -1), v[3], v[4],
                                   VERSION, round(proba, 4), round(poids, 4)))
        cur.execute(f'DELETE FROM "{schema_or}".fait_theme_verbatim WHERE version_modele = %s',
                    (VERSION,))
        cur.executemany(
            f'INSERT INTO "{schema_or}".fait_theme_verbatim '
            "(type_verbatim, id_verbatim, id_theme, date_verbatim, id_produit_dim, "
            "version_modele, probabilite, poids) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            lignes)
        # Les lignes d'annotation qualité recouvertes par le classifieur sont retirées :
        # un même verbatim ne doit jamais porter deux versions de thèmes dans les vues sémantiques.
        cur.execute(f"""
            DELETE FROM "{schema_or}".fait_theme_verbatim old
            WHERE old.version_modele = 'annotated_quality_v1'
              AND EXISTS (SELECT 1 FROM "{schema_or}".fait_theme_verbatim nv
                          WHERE nv.version_modele = %s
                            AND nv.type_verbatim = old.type_verbatim
                            AND nv.id_verbatim = old.id_verbatim)
        """, (VERSION,))
        c.commit()
        par_type = {}
        for l in lignes:
            par_type[l[0]] = par_type.get(l[0], 0) + 1
        print(f"Scoring {VERSION} : {len(verbatims)} verbatims lus, "
              f"{len(lignes)} lignes thème écrites ({par_type}) dans {schema_or}.fait_theme_verbatim")
        return len(lignes)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema-or", default="or")
    ap.add_argument("--schema-argent", default="argent")
    a = ap.parse_args()
    sys.exit(0 if scorer(a.schema_or, a.schema_argent) >= 0 else 1)
