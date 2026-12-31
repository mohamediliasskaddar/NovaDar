"""Lot 6 — Entraînement du classifieur de thèmes (multi-label) et de polarité.

Compare deux approches sur les 3 000 avis annotés (train 2 400 / test 600) :
  - référence : TF-IDF mots (1-2g) + régression logistique, seuil 0,5
  - retenue   : TF-IDF mots + caractères (3-5g), seuils par thème calibrés (validation croisée)
Cible (exemples de résultats) : référence ~0,80, retenue >= 0,85 (F1 macro).
Les textes sont d'abord masqués (téléphones/courriels) — jamais de donnée
personnelle dans le modèle. Artefact : ml/model.pkl (+ ml/resultats.json).
Usage : python ml/entrainer.py
"""
import csv
import json
import os
import re
import sys

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import cross_val_predict, train_test_split
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion, Pipeline

SRC = os.environ.get("NOVADAR_SOURCES", "data/sources/novadar_donnees")
THEMES = ["QUAL_PANNE", "QUAL_FINITION", "CONF_DESC", "LIV_RETARD", "LIV_ETAT",
          "SAV_REPONSE", "SAV_REMB", "PRIX", "POS_GENERAL"]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TEL = re.compile(r"(\+212[ .-]?|0)([1-9])([ .-]?[0-9]{2}){4}")


def masque(texte):
    return TEL.sub("[TÉLÉPHONE]", EMAIL.sub("[COURRIEL]", texte or ""))


def matrice_proba(clf, X):
    p = clf.predict_proba(X)
    if isinstance(p, list):  # OneVsRest binaire : liste d'un proba par label
        return np.column_stack([a[:, 1] if a.shape[1] > 1 else a[:, 0] for a in p])
    return p


def pipeline_reference():
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", OneVsRestClassifier(
            LogisticRegression(max_iter=1000, class_weight="balanced"))),
    ])


def pipeline_retenue():
    union = FeatureUnion([
        ("mots", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("caracteres", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                       min_df=2, sublinear_tf=True)),
    ])
    return Pipeline([
        ("tfidf", union),
        ("clf", OneVsRestClassifier(
            LogisticRegression(max_iter=1000, class_weight="balanced"))),
    ])


def seuils_calibres(modele, X, Y):
    """Seuil par thème maximisant le F1 sur prédictions de validation croisée (train)."""
    proba_cv = matrice_proba(modele, X) if False else None
    # cross_val_predict sur le pipeline complet (3 plis), probas OvR
    p = cross_val_predict(modele, X, Y, cv=3, method="predict_proba")
    if isinstance(p, list):
        proba_cv = np.column_stack([a[:, 1] if a.shape[1] > 1 else a[:, 0] for a in p])
    else:
        proba_cv = p
    seuils = []
    for j in range(Y.shape[1]):
        best_s, best_f1 = 0.5, -1.0
        for s in np.arange(0.15, 0.86, 0.05):
            f1 = f1_score(Y[:, j], proba_cv[:, j] >= s, zero_division=0)
            if f1 > best_f1:
                best_s, best_f1 = float(s), f1
        seuils.append(round(best_s, 2))
    return seuils


def main():
    chemin = os.path.join(SRC, "avis", "avis_annotes_qualite.csv")
    rows = list(csv.DictReader(open(chemin, encoding="utf-8")))
    X = np.array([masque(r["texte"]) for r in rows])
    Y = np.array([[1 if t in r["themes"].split("|") else 0 for t in THEMES] for r in rows])
    polarite = np.array([r["polarite"] for r in rows])
    ids = [r["id_avis"] for r in rows]

    idx_train, idx_test = train_test_split(
        np.arange(len(rows)), test_size=600, random_state=42)
    Xtr, Xte = X[idx_train], X[idx_test]
    Ytr, Yte = Y[idx_train], Y[idx_test]

    ref = pipeline_reference().fit(Xtr, Ytr)
    proba_ref = matrice_proba(ref, Xte)
    f1_ref = [f1_score(Yte[:, j], proba_ref[:, j] >= 0.5, zero_division=0) for j in range(len(THEMES))]

    retenue = pipeline_retenue()
    seuils = seuils_calibres(retenue, Xtr, Ytr)
    retenue.fit(Xtr, Ytr)
    proba_ret = matrice_proba(retenue, Xte)
    f1_ret = [f1_score(Yte[:, j], proba_ret[:, j] >= seuils[j], zero_division=0)
              for j in range(len(THEMES))]
    macro_ref = float(np.mean(f1_ref))
    macro_ret = float(np.mean(f1_ret))

    # Polarité depuis le texte seul (comparaison : la note fait mieux pour les avis, cf. rapport)
    pol_clf = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ]).fit(Xtr, polarite[idx_train])
    f1_pol = float(f1_score(polarite[idx_test], pol_clf.predict(Xte), average="macro", zero_division=0))

    # Erreurs d'annotation probables : étiquette annotée très improbable sous le modèle retenu
    proba_train = matrice_proba(retenue, Xtr)
    erreurs = []
    for i, ligne in enumerate(idx_train):
        p = proba_train[i]
        annote = [THEMES[j] for j in range(len(THEMES)) if Ytr[i, j] == 1]
        probas_annotees = [p[THEMES.index(t)] for t in annote]
        jmax = int(np.argmax(p))
        if probas_annotees and min(probas_annotees) < 0.10 and p[jmax] > 0.90 and THEMES[jmax] not in annote:
            erreurs.append({"id_avis": ids[ligne], "annote": "|".join(annote),
                            "predite": THEMES[jmax], "proba_predite": round(float(p[jmax]), 3),
                            "texte": X[ligne][:160]})
    erreurs = erreurs[:50]
    os.makedirs("captures", exist_ok=True)
    with open("captures/annot_errors.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id_avis", "annote", "predite", "proba_predite", "texte"])
        w.writeheader(); w.writerows(erreurs)

    print(f"{'Theme':16s} {'Test':>5s} {'F1 ref':>7s} {'F1 retenue':>10s} {'Seuil':>6s}")
    for j, t in enumerate(THEMES):
        print(f"{t:16s} {int(Yte[:, j].sum()):5d} {f1_ref[j]:7.2f} {f1_ret[j]:10.2f} {seuils[j]:6.2f}")
    print(f"F1 macro                {macro_ref:7.2f} {macro_ret:10.2f}")
    print(f"F1 macro polarité (texte seul) : {f1_pol:.2f}")
    print(f"Erreurs d'annotation probables (train) : {len(erreurs)} (captures/annot_errors.csv)")

    version = "v1-tfidf-mc-seuils-calibres"
    os.makedirs("ml", exist_ok=True)
    joblib.dump({"pipeline": retenue, "pipeline_reference": ref,
                 "themes": THEMES, "seuils": seuils, "version": version,
                 "polarite_pipeline": pol_clf}, "ml/model.pkl")
    resultats = {
        "version": version, "n_train": int(len(idx_train)), "n_test": int(len(idx_test)),
        "f1_macro_reference": round(macro_ref, 3), "f1_macro_retenue": round(macro_ret, 3),
        "f1_polarite_texte_seul": round(f1_pol, 3),
        "erreurs_annotation_probables": len(erreurs),
        "par_theme": {t: {"f1_reference": round(float(f1_ref[j]), 3),
                          "f1_retenue": round(float(f1_ret[j]), 3),
                          "seuil": seuils[j]} for j, t in enumerate(THEMES)},
    }
    with open("ml/resultats.json", "w", encoding="utf-8") as f:
        json.dump(resultats, f, indent=2, ensure_ascii=False)

    # MLflow (registre local sqlite ml/mlflow.db, gitignoré) — best effort, ne bloque jamais l'entraînement
    try:
        os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")  # backend fichiers local (solo)
        import mlflow
        mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "file:ml/mlruns"))
        mlflow.set_experiment("novadar_themes")
        with mlflow.start_run(run_name=version):
            mlflow.log_param("modele", "tfidf mots+caracteres + logreg OvR, seuils calibres CV")
            mlflow.log_metric("f1_macro_reference", macro_ref)
            mlflow.log_metric("f1_macro_retenue", macro_ret)
            mlflow.log_metric("f1_polarite", f1_pol)
            mlflow.log_artifact("ml/model.pkl")
            mlflow.log_artifact("ml/resultats.json")
        print("MLflow : run journalisé (file:ml/mlruns)")
    except Exception as e:
        print(f"MLflow indisponible ({type(e).__name__}: {e}) — registre local json conservé")
    return 0


if __name__ == "__main__":
    sys.exit(main())
