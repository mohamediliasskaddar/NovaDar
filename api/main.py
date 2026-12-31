"""Lot 6 — API du classifieur de thèmes NovaDar (FastAPI).

GET  /health   -> version du modèle et thèmes servis
POST /predict  -> {"texts": [...]} : thèmes (seuils calibrés), probabilités,
                  termes les plus contributifs par thème, polarité texte.
Les textes entrants sont masqués (téléphone/courriel) avant toute prédiction.
Lancement local : uvicorn api.main:app --port 8000
"""
import os
import re

import joblib
import numpy as np
from fastapi import FastAPI
from pydantic import BaseModel

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TEL = re.compile(r"(\+212[ .-]?|0)([1-9])([ .-]?[0-9]{2}){4}")

_ART = joblib.load(os.environ.get("NOVADAR_MODEL", "ml/model.pkl"))
PIPE = _ART["pipeline"]
THEMES = _ART["themes"]
SEUILS = _ART["seuils"]
VERSION = _ART["version"]
FEATURES = PIPE.named_steps["tfidf"].get_feature_names_out()
ESTIMATEURS = PIPE.named_steps["clf"].estimators_


def masque(texte):
    return TEL.sub("[TÉLÉPHONE]", EMAIL.sub("[COURRIEL]", texte or ""))


def _probas(X):
    p = PIPE.predict_proba(X)
    if isinstance(p, list):
        return np.column_stack([a[:, 1] if a.shape[1] > 1 else a[:, 0] for a in p])
    return p


def _termes_contributifs(X_tfidf, j, n=3):
    """Top termes par contribution coef * tfidf pour le thème j, sur ce texte."""
    coef = ESTIMATEURS[j].coef_[0]
    contribs = X_tfidf.multiply(coef).tocoo()
    paires = [(int(k), float(v)) for k, v in zip(contribs.col, contribs.data) if v > 0]
    paires.sort(key=lambda kv: -kv[1])
    return [str(FEATURES[k]).split("__", 1)[-1].strip() for k, _ in paires[:n]]


class Demande(BaseModel):
    texts: list[str]


app = FastAPI(title="NovaDar — classifieur de thèmes", version=VERSION)


@app.get("/health")
def health():
    return {"statut": "ok", "version": VERSION, "themes": THEMES, "seuils": SEUILS}


@app.post("/predict")
def predict(demande: Demande):
    textes = [masque(t) for t in demande.texts]
    if not textes:
        return {"version": VERSION, "predictions": []}
    probas = _probas(textes)
    X_tfidf = PIPE.named_steps["tfidf"].transform(textes)
    polarites = _ART["polarite_pipeline"].predict(textes)
    predictions = []
    for i, texte in enumerate(textes):
        retenus = []
        for j, theme in enumerate(THEMES):
            if probas[i, j] >= SEUILS[j]:
                retenus.append({
                    "code": theme,
                    "probabilite": round(float(probas[i, j]), 4),
                    "termes_contributifs": _termes_contributifs(X_tfidf[i], j),
                })
        predictions.append({
            "texte_masque": texte,
            "themes": retenus,
            "polarite_predite": str(polarites[i]),
        })
    return {"version": VERSION, "predictions": predictions}
