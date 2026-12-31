"""Lot 6 — Surveillance de dérive (PSI) : longueur des tickets et distribution des thèmes.

Référence : distribution d'avant le changement (janvier 2026). PSI hebdomadaire
sur la longueur des descriptions de tickets (tronquées par le nouvel outil au
02/02/2026) + PSI mensuel de la distribution des thèmes prédits (fév. vs janv.).
Seuil d'alerte : PSI > 0,25. Usage : python ml/derive.py [> captures/log_derive.txt]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np  # noqa: E402
import psycopg2  # noqa: E402
from ingestion.extraire import DSN  # noqa: E402


def psi(baseline, courant, bords):
    def parts(x):
        idx = np.digitize(x, bords[1:-1])
        return np.array([(idx == k).mean() for k in range(len(bords) - 1)])
    p, q = parts(baseline), parts(courant)
    eps = 1e-4
    p, q = np.clip(p, eps, None), np.clip(q, eps, None)
    return float(np.sum((q - p) * np.log(q / p)))


def main():
    alertes = []
    with psycopg2.connect(DSN) as c, c.cursor() as cur:
        cur.execute("""
            select ouvert_le::date, length(description_masquee)
            from argent.stg_tickets
            where description_masquee <> '' and ouvert_le >= DATE '2025-09-01'
        """)
        lignes = cur.fetchall()
    dates = np.array([l[0] for l in lignes], dtype="datetime64[D]")
    longueurs = np.array([l[1] for l in lignes], dtype=float)
    base = longueurs[dates < np.datetime64("2026-02-02")]
    bords = np.unique(np.percentile(base, np.linspace(0, 100, 11)))
    print(f"Baseline : {len(base)} tickets avant le 02/02/2026 (longueur médiane {np.median(base):.0f} car.)")
    jours = (dates - np.datetime64("2026-01-01")).astype("timedelta64[D]").astype(int)
    semaines = sorted(set((jours // 7).tolist()))
    for debut_sem in semaines:
        sel = (jours // 7) == debut_sem
        if sel.sum() < 20:
            continue
        valeur = psi(base, longueurs[sel], bords)
        debut = np.datetime64("2026-01-01") + np.timedelta64(int(debut_sem) * 7, "D")
        marque = "ALERTE" if valeur > 0.25 else "ok"
        if valeur > 0.25:
            alertes.append(f"longueur tickets semaine du {debut} PSI={valeur:.2f}")
        print(f"semaine du {debut} : {int(sel.sum())} tickets, longueur médiane {np.median(longueurs[sel]):.0f}, PSI={valeur:.3f} [{marque}]")

    # PSI de la distribution des thèmes (janv. = référence, fév. = courant)
    with psycopg2.connect(DSN) as c, c.cursor() as cur:
        cur.execute("""
            select th.code_theme, count(*)
            from "or".fait_theme_verbatim ft join "or".dim_theme th using (id_theme)
            where ft.version_modele like 'v1-%'
              and ft.date_verbatim >= DATE '2026-01-01' and ft.date_verbatim < DATE '2026-02-01'
            group by 1
        """)
        jan = dict(cur.fetchall())
        cur.execute("""
            select th.code_theme, count(*)
            from "or".fait_theme_verbatim ft join "or".dim_theme th using (id_theme)
            where ft.version_modele like 'v1-%'
              and ft.date_verbatim >= DATE '2026-02-01' and ft.date_verbatim < DATE '2026-03-01'
            group by 1
        """)
        fev = dict(cur.fetchall())
    if jan and fev:
        themes = sorted(set(jan) | set(fev))
        pj = np.array([jan.get(t, 0) for t in themes], dtype=float); pj /= pj.sum()
        pf = np.array([fev.get(t, 0) for t in themes], dtype=float); pf /= pf.sum()
        eps = 1e-4
        valeur = float(np.sum((np.clip(pf, eps, None) - np.clip(pj, eps, None))
                               * np.log(np.clip(pf, eps, None) / np.clip(pj, eps, None))))
        marque = "ALERTE" if valeur > 0.25 else "ok"
        print(f"Thèmes prédits fév. 2026 vs janv. 2026 : PSI={valeur:.3f} [{marque}]")
        if valeur > 0.25:
            alertes.append(f"distribution des thèmes PSI={valeur:.2f}")
    else:
        print("Thèmes prédits : janvier ou février absent (scorer pas encore exécuté sur cette période)")

    print("DÉRIVE:", "ALERTE " + "; ".join(alertes) if alertes else "aucune alerte (PSI <= 0,25)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
