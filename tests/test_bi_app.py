"""Lot 5 — Test de rendu des tableaux de bord Streamlit (AppTest, sans navigateur).

Exécute chaque page, vérifie qu'aucune exception ne survient et que les cartes
KPI stratégiques affichent les valeurs attendues (2025).
Usage : python tests/test_bi_app.py [> captures/log_bi_app.txt]
"""
import os
import sys
import warnings

warnings.filterwarnings("ignore")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from streamlit.testing.v1 import AppTest  # noqa: E402

PAGES = [
    "Stratégique (DG)",
    "Tactique (Expérience client / Logistique)",
    "Opérationnel (Service client / Magasins)",
    "Fiches KPI",
]


def main():
    echecs = []
    for page in PAGES:
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        at = AppTest.from_file(os.path.join(racine, "bi", "app.py"), default_timeout=120)
        at.run()
        if at.radio:
            at.radio[0].set_value(page).run()
        if at.exception:
            echecs.append(f"{page}: exception {at.exception[0].value}")
            print(f"[{page}] EXCEPTION {at.exception[0].value}")
        else:
            metriques = [m.value for m in at.metric]
            print(f"[{page}] OK — métriques: {metriques[:8]}")
            if page.startswith("Stratégique"):
                # KPI-01 2025 = 6,77 % doit apparaître dans les cartes
                if not any("6,7" in str(v) or "6.7" in str(v) for v in metriques):
                    echecs.append("KPI-01 2025 (6,77 %) absent des cartes stratégiques")
    print("BI APP:", "OK" if not echecs else f"ÉCHEC {echecs}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
