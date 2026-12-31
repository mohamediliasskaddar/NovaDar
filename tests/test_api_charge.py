"""Lot 6 — Test de l'API classifieur : prédiction panne + latence (< 200 ms/appel).

Usage : python tests/test_api_charge.py [> captures/api_tests.txt]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
from fastapi.testclient import TestClient  # noqa: E402
from api.main import app  # noqa: E402

TEXTES = [
    "Le moteur s'est arrêté au bout de 4 jours. Temps d'attente au téléphone beaucoup trop long.",
    "Livraison avec 12 jours de retard, sans prévenir. Toujours pas remboursé après 2 jours.",
    "Excellent produit, utilisation quotidienne sans souci. Bon rapport qualité-prix. "
    "Rappelez-moi au 0612345678 ou par courriel a.b@exemple.ma",
]


def main():
    client = TestClient(app)
    sante = client.get("/health").json()
    print(f"/health -> {sante}")
    durees = []
    echec = False
    for i in range(20):
        t0 = time.time()
        r = client.post("/predict", json={"texts": TEXTES})
        durees.append((time.time() - t0) * 1000)
        assert r.status_code == 200, r.text
    durees.sort()
    p95 = durees[int(0.95 * len(durees)) - 1]
    print(f"/predict x20 (3 textes) : médiane {durees[len(durees)//2]:.1f} ms, p95 {p95:.1f} ms, max {durees[-1]:.1f} ms")
    if durees[len(durees) // 2] > 200:
        print("ÉCHEC latence médiane > 200 ms"); echec = True

    r = client.post("/predict", json={"texts": TEXTES}).json()
    for pred in r["predictions"]:
        print("-", [t["code"] for t in pred["themes"]], pred["polarite_predite"],
              "| termes:", {t["code"]: t["termes_contributifs"] for t in pred["themes"]})
    codes0 = [t["code"] for t in r["predictions"][0]["themes"]]
    if "QUAL_PANNE" not in codes0:
        print("ÉCHEC : QUAL_PANNE attendu sur le premier texte"); echec = True
    if "@" in r["predictions"][2]["texte_masque"] or "0612345678" in r["predictions"][2]["texte_masque"]:
        print("ÉCHEC : données personnelles non masquées dans la réponse"); echec = True
    print("API:", "ÉCHEC" if echec else "OK")
    return 1 if echec else 0


if __name__ == "__main__":
    sys.exit(main())
