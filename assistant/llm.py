"""Lot 7 — Client LLM hybride : Groq (cloud) -> NVIDIA (cloud) -> Ollama local -> extractif.

Règles (docs/02 §2.1) : timeouts courts, repli automatique sur 429/indisponibilité,
clés API uniquement depuis l'environnement/`.env` (jamais journalisées),
contenu sensible (confidentiel ou nominatif) routé vers le local uniquement,
la question est masquée avant tout envoi cloud.
Le LLM interprète et rédige ; il n'écrit jamais de SQL et ne calcule aucun chiffre.
"""
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.request

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TEL = re.compile(r"(\+212[ .-]?|0)([1-9])([ .-]?[0-9]{2}){4}")


def _charger_env():
    if os.path.exists(".env"):
        for ligne in open(".env", encoding="utf-8"):
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#") and "=" in ligne:
                k, v = ligne.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_charger_env()


def masque(texte):
    return TEL.sub("[TÉLÉPHONE]", EMAIL.sub("[COURRIEL]", texte or ""))


def _post(url, payload, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _appel_cloud(fournisseur, messages, timeout):
    if fournisseur == "groq":
        cle, modele = os.environ.get("GROQ_API_KEY", ""), os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        url = "https://api.groq.com/openai/v1/chat/completions"
    else:
        cle = os.environ.get("NVIDIA_API_KEY", "")
        modele = os.environ.get("NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
        url = "https://integrate.api.nvidia.com/v1/chat/completions"
    if not cle:
        raise RuntimeError(f"clé {fournisseur} absente")
    corps = {"model": modele, "messages": messages, "temperature": 0, "max_tokens": 1200}
    if fournisseur == "nvidia" and "nemotron" in modele:
        corps["chat_template_kwargs"] = {"enable_thinking": False}
    d = _post(url, corps, {"Authorization": f"Bearer {cle}"}, timeout)
    return d["choices"][0]["message"]["content"] or ""


def _appel_ollama(messages, timeout, json_mode=False):
    hote = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    modele = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
    # Contexte long (synthèse) : le modèle léger répond plus vite que le 7B code.
    if sum(len(m.get("content", "")) for m in messages) > 3000 and os.environ.get("OLLAMA_MODEL_LIGHT"):
        modele = os.environ["OLLAMA_MODEL_LIGHT"]
    corps = {"model": modele, "messages": messages, "stream": False,
             "options": {"temperature": 0, "num_predict": 400}}
    if json_mode:
        corps["format"] = "json"
    d = _post(f"{hote}/api/chat", corps, {}, timeout)
    return d["message"]["content"] or ""


def chat(messages, json_mode=False, sensible=False):
    """Chaîne de repli complète. Retourne dict(texte, provider, modele, latence_ms, replis)."""
    ordre = [s.strip() for s in os.environ.get("LLM_ORDER", "groq,nvidia,ollama,extractif").split(",") if s.strip()]
    timeout = float(os.environ.get("LLM_TIMEOUT_S", "30"))
    replis = []
    for nom in ordre:
        t0 = time.time()
        try:
            if nom in ("groq", "nvidia"):
                if sensible:
                    replis.append(f"{nom}:sauté (contenu sensible, local uniquement)")
                    continue
                texte = _appel_cloud(nom, messages, timeout)
                modele = os.environ.get("GROQ_MODEL" if nom == "groq" else "NVIDIA_MODEL", "?")
            elif nom == "ollama":
                long_prompt = sum(len(m.get("content", "")) for m in messages) > 3000
                texte = _appel_ollama(messages, max(timeout, 180.0 if long_prompt else 90.0), json_mode)
                modele = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
            elif nom == "extractif":
                continue
            else:
                continue
            if texte.strip():
                return {"texte": texte, "provider": nom, "modele": modele,
                        "latence_ms": round((time.time() - t0) * 1000), "replis": replis}
            replis.append(f"{nom}:réponse vide")
        except Exception as e:
            replis.append(f"{nom}:{type(e).__name__}")
    return {"texte": None, "provider": "extractif", "modele": "règles", "latence_ms": 0, "replis": replis}


def _json_libre(texte):
    """Extrait le premier objet JSON d'une réponse libre."""
    i = texte.find("{")
    if i < 0:
        return None
    profondeur = 0
    for j in range(i, len(texte)):
        if texte[j] == "{":
            profondeur += 1
        elif texte[j] == "}":
            profondeur -= 1
            if profondeur == 0:
                try:
                    return json.loads(texte[i:j + 1])
                except json.JSONDecodeError:
                    return None
    return None


def _normalise(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


# ---------------------------------------------------------------------------
# Parser extractif déterministe (repli hors-ligne et filet de sécurité)
# ---------------------------------------------------------------------------
_MOTIFS_MESURE = [
    ("avis negatifs par theme", "avis_negatifs_par_theme"),
    ("part des avis negatifs", "pct_avis_negatifs_panne"),
    ("avis negatif panne", "pct_avis_negatifs_panne"),
    ("taux de retour", "taux_retour"),
    ("livraison a temps", "taux_livraison_a_temps"),
    ("colis endommage", "pct_colis_endommages"),
    ("endommage", "pct_colis_endommages"),
    ("tickets pour 100", "tickets_pour_100_cmd"),
    ("delai de resolution", "delai_median_tickets"),
    ("delai de traitement", "delai_median_tickets"),
    ("cout des remboursements", "cout_rembourses_dh"),
    ("rembourse", "cout_rembourses_dh"),
    ("note moyenne", "note_moyenne_avis"),
    ("nps", "nps"),
    ("unites vendues", "unites_vendues"),
    ("unites retournees", "unites_retournees"),
    ("unites defectueuses", "unites_defaut"),
    ("taux de defaut", "unites_defaut"),
    ("plus de retours", "taux_retour"),
    ("le plus de retours", "taux_retour"),
]
_MOTIFS_AXE = [
    ("par categorie", "categorie"), ("par produit", "produit"), ("par fournisseur", "fournisseur"),
    ("par region", "region"), ("par transporteur", "transporteur"), ("par canal", "canal"),
    ("par segment", "segment"), ("par source", "source"), ("par theme", "theme"),
    ("par mois", "mois"), ("mensuel", "mois"), ("par semaine", "semaine"), ("par annee", "annee"),
    ("par mois de commande", "mois"),
]
_REGIONS = ["Sud", "Nord", "Centre", "Oriental", "Fès-Meknès"]
_CATEGORIES = ["Petit électroménager", "Gros électroménager", "Téléphonie", "Informatique", "Maison et décoration"]
_TRANSPORTEURS = ["SahelLog", "RapidColis", "AtlasExpress"]
_STOP = {"montre", "moi", "quel", "quelle", "quels", "quelles", "pourquoi", "pour", "les", "des", "une", "est",
         "taux", "de", "du", "par", "en", "a", "au", "aux", "et", "le", "la", "il", "elle", "ca", "va", "mieux",
         "donne", "moi", "sur", "avec", "sans", "chez", "dans", "est", "sont", "ete", "cette", "cet", "ce"}


def parseur_extractif(question):
    """Retourne une requête sémantique (dict) ou None si ambiguë/hors catalogue."""
    q = _normalise(question)
    mesure = None
    for motif, nom in _MOTIFS_MESURE:
        if motif in q:
            mesure = nom
            break
    if mesure is None and "retour" in q:
        mesure = "taux_retour"
    if mesure is None:
        return None
    axes = []
    for motif, axe in _MOTIFS_AXE:
        if motif in q and axe not in axes:
            if mesure == "tickets_pour_100_cmd" and axe != "annee":
                continue
            axes.append(axe)
    if "fournisseur" in q and mesure == "taux_retour" and not axes:
        axes = ["fournisseur"]
    filtres = {}
    for region in _REGIONS:
        if _normalise(region) in q:
            filtres["region"] = region
    for cat in _CATEGORIES:
        if _normalise(cat) in q:
            filtres["categorie"] = cat
    for tr in _TRANSPORTEURS:
        if _normalise(tr) in q:
            filtres["transporteur"] = tr
    m = re.search(r"\bf0[1-7]\b", q)
    if m:
        filtres["fournisseur"] = m.group(0).upper()
    if "blender vitalis 600" in q or "bld-600" in q:
        filtres["sku"] = "PEM-BLD-600"
    elif "blender vitalis 800" in q or "bld-800" in q:
        filtres["sku"] = "PEM-BLD-800"
    elif "hachoir vitalis" in q or "hac-300" in q:
        filtres["sku"] = "PEM-HAC-300"
    annees = [int(a) for a in re.findall(r"\b(20\d{2})\b", question)]
    periode = {}
    if annees:
        periode = {"annee_debut": min(annees), "annee_fin": max(annees)}
        if "annee" not in axes and "mois" not in axes and len(annees) == 1:
            filtres.setdefault("annee", annees[0])
    comparaison = "annee_precedente" if ("vs" in q or "par rapport" in q or "compar" in q) else None
    if q.strip().startswith("pourquoi") or "pourquoi" in q:
        type_q = "pourquoi"
    else:
        type_q = "kpi"
    mots = [w for w in re.findall(r"[a-z0-9-]{4,}", q) if w not in _STOP]
    return {"mesure": mesure, "axes": axes, "filtres": filtres, "periode": periode,
            "comparaison": comparaison, "type_graphique": None,
            "type_question": type_q, "mots_cles": mots[:8]}


PROMPT_SYSTEME = """Tu traduis une question de pilotage en une requête sémantique JSON, sans aucun calcul ni SQL.
Mesures autorisées : taux_retour, unites_vendues, unites_retournees, unites_defaut, cout_rembourses_dh, nps, note_moyenne_avis, taux_livraison_a_temps, pct_colis_endommages, tickets_pour_100_cmd, delai_median_tickets, pct_avis_negatifs_panne, avis_negatifs_par_theme.
Axes autorisés : mois, semaine, annee, categorie, produit, fournisseur, region, canal, transporteur, segment, source, theme.
Réponds UNIQUEMENT avec un objet JSON : {"mesure": "...", "axes": [...], "filtres": {...}, "periode": {"annee_debut": int|null, "annee_fin": int|null}, "comparaison": "annee_precedente"|null, "type_graphique": null, "type_question": "kpi"|"pourquoi"|"ambiguë", "mots_cles": [...]}.
Si la question ne désigne aucune mesure du catalogue, mets mesure à null et type_question à "ambiguë"."""


def interpreter(question):
    """Question -> (requête dict ou None, info provider). LLM d'abord, extractif en repli."""
    q = masque(question)
    res = chat([{"role": "system", "content": PROMPT_SYSTEME},
                {"role": "user", "content": q}], json_mode=True)
    if res["texte"]:
        brut = _json_libre(res["texte"])
        if brut and brut.get("mesure"):
            res["source"] = "llm"
            return brut, res
    brut = parseur_extractif(question)
    res["source"] = "extractif"
    return brut, res
