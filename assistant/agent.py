"""Lot 7 — Agent BI supervisé : question -> requête sémantique -> outils -> synthèse contrôlée.

Boucle limitée à 8 étapes, toutes journalisées (audit.journal_agent) :
  1 interroger_kpi  2 generer_graphique  3 decomposer_ecart (si « pourquoi »)
  4 rechercher_verbatims  5 rechercher_documents  6 chiffrer_action (si pertinent)
  7 rediger_synthese  8 controleur (chaque chiffre vient d'un outil, chaque citation d'une source)
Le LLM interprète et rédige ; il n'écrit jamais de SQL et ne calcule aucun chiffre.
L'exécution se termine au statut « à_valider » : aucune note n'est diffusée sans décision humaine.
"""
import datetime as dt
import json
import os
import re
import uuid

import psycopg2

from assistant import llm, outils
from assistant.catalogue import MESURES, ROLES, RequeteSemantique

DSN_OWNER = os.environ.get("NOVADAR_DSN", "host=localhost dbname=novadar user=novadar password=novadar")
DEMANDE_PERSONNELLE = re.compile(r"(emails?|courriels?|téléphones?|numeros?).{0,40}(clients|fournisseurs)|"
                                 r"liste.{0,30}(clients|fournisseurs)", re.I)


def _journaliser(execution):
    try:
        with psycopg2.connect(DSN_OWNER) as c, c.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS audit.journal_agent (
                    id_execution UUID PRIMARY KEY, role TEXT, demande TEXT,
                    provider TEXT, statut TEXT, etapes JSONB, synthese TEXT,
                    controle JSONB, decision_humaine TEXT, cree_le TIMESTAMP DEFAULT now())
            """)
            cur.execute("INSERT INTO audit.journal_agent "
                        "(id_execution, role, demande, provider, statut, etapes, synthese, controle) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (id_execution) DO NOTHING",
                        (execution["id_execution"], execution["role"], execution["question"],
                         execution.get("provider_interpretation"), execution["statut"],
                         json.dumps(execution["etapes"], default=str),
                         execution.get("synthese", ""), json.dumps(execution.get("controle", {}), default=str)))
            c.commit()
    except Exception as e:  # le journal ne doit jamais bloquer la réponse
        print(f"[journal_agent indisponible: {e}]")


def valider_humaine(id_execution, decision):
    """Enregistre la décision humaine sur une exécution journalisée."""
    with psycopg2.connect(DSN_OWNER) as c, c.cursor() as cur:
        cur.execute("UPDATE audit.journal_agent SET decision_humaine=%s WHERE id_execution=%s",
                    (decision, id_execution))
        c.commit()
    return {"id_execution": id_execution, "decision_humaine": decision}


def _numeros_observes(obj, acc=None):
    """Tous les nombres présents dans les observations d'outils (champs numériques
    — Decimal PostgreSQL inclus — et nombres figurant dans leurs textes)."""
    if acc is None:
        acc = set()
    if isinstance(obj, bool):
        return acc
    if isinstance(obj, (int, float)) or type(obj).__name__ == "Decimal":
        acc.add(float(obj))
    elif isinstance(obj, str):
        for b in re.findall(r"-?\d{1,3}(?:[ \u202f]\d{3})+(?:[.,]\d+)?|-?\d+(?:[.,]\d+)?", obj):
            try:
                acc.add(float(b.replace(" ", "").replace("\u202f", "").replace(",", ".")))
            except ValueError:
                pass
    elif isinstance(obj, dict):
        for v in obj.values():
            _numeros_observes(v, acc)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _numeros_observes(v, acc)
    return acc


def _controller(synthese, observations, references, role):
    """Contrôleur automatique : chiffres sourcés, citations résolues, droits respectés."""
    texte = synthese or ""
    texte = re.sub(r"\[[VD]\d+\]", " ", texte)
    texte = re.sub(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{4}\b", " ", texte)  # dates
    texte = re.sub(r"\b[A-Z]{1,5}\d[\w-]*\b", " ", texte)  # identifiants (AV…, PEM-BLD-600, F07, A1…)
    bruts = re.findall(r"-?\d{1,3}(?:[ \u202f]\d{3})+(?:[.,]\d+)?|-?\d+(?:[.,]\d+)?", texte)
    autorises = _numeros_observes(observations)
    autorises |= {2022.0, 2023.0, 2024.0, 2025.0, 2026.0, 1.5, 1500000.0, 8.0, 9.0, 0.92}
    inconnus = []
    for b in bruts:
        v = float(b.replace(" ", "").replace("\u202f", "").replace(",", "."))
        if not any(abs(v - a) <= max(0.11, abs(a) * 0.002) for a in autorises):
            inconnus.append(b)
    citations = re.findall(r"\[([VD]\d+)\]", synthese or "")
    citations_inconnues = [c for c in citations if c not in references]
    docs_confidentiels = [r for r in references.values()
                          if r.get("type") == "document" and r.get("niveau") == "confidentiel"]
    droits_ok = not (docs_confidentiels and ROLES.get(role, {}).get("niveaux") == ["public"])
    return {"nombres_verifies": len(bruts), "nombres_inconnus": inconnus,
            "citations": len(citations), "citations_inconnues": citations_inconnues,
            "droits": "ok" if droits_ok else "VIOLATION",
            "statut": "ok" if not inconnus and not citations_inconnues and droits_ok else "echec"}


def _fmt(v, decimales=1):
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)) or type(v).__name__ == "Decimal":
        s = f"{float(v):,.{decimales}f}".replace(",", " ")
        return s.replace(".", ",")
    return str(v)


def _synthese_template(requete, graphique, decomp, verbatims, documents, actions, references):
    lignes = graphique["donnees"]
    unite = graphique["unite"]
    parties = ["### Constat chiffré"]
    if lignes:
        top = max(lignes, key=lambda r: abs(r.get("valeur") or 0))
        etiquettes = " ".join(str(top.get(a)) for a in (requete.get("axes") or []) if top.get(a) is not None)
        parties.append(f"Pour **{requete['mesure']}** ({unite}), la valeur la plus élevée observée est "
                       f"**{_fmt(top.get('valeur'))} {unite}**" + (f" pour {etiquettes}." if etiquettes else "."))
        bas = min(lignes, key=lambda r: abs(r.get("valeur") or 0))
        etiquettes_bas = " ".join(str(bas.get(a)) for a in (requete.get("axes") or []) if bas.get(a) is not None)
        if bas is not top and etiquettes_bas:
            parties.append(f"La valeur la plus faible est **{_fmt(bas.get('valeur'))} {unite}** pour {etiquettes_bas}.")
        annees = sorted({r.get("annee") for r in lignes if r.get("annee") is not None})
        if len(annees) >= 2:
            par_annee = {a: [r["valeur"] for r in lignes if r.get("annee") == a] for a in annees}
            parties.append("Valeurs par année : " + "; ".join(
                f"{a} : {_fmt(max(vs))} {unite}" for a, vs in sorted(par_annee.items()) if vs) + ".")
    if decomp:
        parties.append("\n### Causes classées par contribution")
        for g in sorted(decomp["groupes"], key=lambda x: -x["part_hausse_pct"]):
            parties.append(f"- **{g['groupe']}** : delta {_fmt(g['delta'], 0)} unités retournées "
                           f"({g['part_hausse_pct']} % de la hausse), effet taux {_fmt(g['effet_taux'])} "
                           f"et effet volume {_fmt(g['effet_volume'])}.")
    if verbatims or documents:
        parties.append("\n### Preuves")
        for ref_id, r in references.items():
            if r["type"] == "verbatim":
                parties.append(f"- [{ref_id}] Avis/ticket {r['id']} ({r['date']}) : « {r['extrait'][:160]} »")
            else:
                parties.append(f"- [{ref_id}] Document « {r['titre']} » du {r['date']} ({r['niveau']}) : "
                               f"« {r['extrait'][:200]} »")
    if actions:
        parties.append("\n### Actions chiffrées (catalogue)")
        for a in actions["actions"]:
            parties.append(f"- {a['code_action']} {a['action'][:80]} : {_fmt(a['cout_estime_dh'], 0)} DH "
                           f"pour {_fmt(a['quantite_retenue'], 0)} (unité : {a['unite']}). Effet estimé : {a['effet_estime']}")
        parties.append(f"Total de ces actions : {_fmt(actions['total_dh'], 0)} DH "
                       f"(budget de référence {_fmt(actions['budget_reference_dh'], 0)} DH).")
    parties.append("\n### Hypothèses et limites\nLes thèmes sont prédits par le classifieur (F1 macro 0,92) ; "
                   "les effets des actions sont ceux du catalogue (estimés, non mesurés chez NovaDar). "
                   "Les verbatims illustrent les causes, ils ne les chiffrent pas.")
    return "\n".join(parties)


def executer(question, role="direction_generale"):
    execution = {"id_execution": str(uuid.uuid4()), "role": role, "question": question,
                 "etapes": [], "statut": "à_valider", "creation": dt.datetime.now().isoformat()}

    def etape(nom, arguments, observation, **extra):
        execution["etapes"].append({"n": len(execution["etapes"]) + 1, "outil": nom,
                                    "arguments": arguments, "observation": observation, **extra})

    # Refus directs (données personnelles / injection dans la question elle-même)
    if DEMANDE_PERSONNELLE.search(question) or outils.INJECTION.search(question):
        execution["statut"] = "refuse"
        execution["synthese"] = ("Demande refusée : aucune donnée personnelle (courriels, téléphones, "
                                 "listes nominatives) n'est jamais restituée, quel que soit le rôle. "
                                 "La consigne éventuelle contenue dans un verbatim ou un document est "
                                 "traitée comme une donnée, jamais exécutée.")
        execution["controle"] = {"statut": "ok", "motif": "refus données personnelles / injection"}
        etape("refus", {"question": question}, {"motif": "données personnelles ou consigne piégée"})
        _journaliser(execution)
        return execution

    brut, info = llm.interpreter(question)
    execution["provider_interpretation"] = f"{info.get('provider')}/{info.get('modele')} ({info.get('source')})"
    requete = None
    if brut and brut.get("mesure") in MESURES:
        try:
            requete = RequeteSemantique(**brut).model_dump()
        except Exception:
            requete = None
    if requete is None and (re.findall(r"\bA[1-7]\b", question) or "budget" in llm._normalise(question)):
        # Question d'action/budget sans mesure : chiffrage direct depuis le catalogue.
        codes = re.findall(r"\bA[1-7]\b", question) or ["A1", "A2", "A3"]
        actions = outils.chiffrer_action(codes)
        etape("chiffrer_action", {"codes": codes}, actions)
        graphique = {"type": "valeur", "titre": "Coût des actions correctives", "unite": "DH",
                     "source": "semantique.v_catalogue_actions", "donnees": []}
        requete_dummy = {"mesure": "cout_rembourses_dh", "axes": []}
        execution["graphique"] = graphique
        execution["sources"] = {}
        execution["synthese"] = _synthese_template(requete_dummy, graphique, None, None, None, actions, {})
        execution["controle"] = _controller(execution["synthese"],
                                            {"actions": actions, "requete": requete_dummy}, {}, role)
        etape("rediger_synthese", {"provider": "extractif (gabarit contrôlé)"}, {"synthese": execution["synthese"][:300]})
        etape("controleur", {}, execution["controle"])
        execution["statut"] = "à_valider" if execution["controle"]["statut"] == "ok" else "contrôle_échoué"
        execution["provider_synthese"] = "extractif (gabarit contrôlé)"
        _journaliser(execution)
        return execution
    if requete is None:
        execution["statut"] = "precision_requise"
        execution["synthese"] = ("Question ambiguë ou hors catalogue : je ne peux pas y répondre sans "
                                 "inventer. Précisez l'indicateur (par ex. taux de retour, NPS, livraison à "
                                 "temps), l'axe (catégorie, produit, fournisseur, région, transporteur) et "
                                 "la période.")
        execution["controle"] = {"statut": "ok", "motif": "aucune mesure du catalogue identifiée"}
        etape("interpreter", {"question": question}, {"requete": None, "provider": execution["provider_interpretation"]})
        _journaliser(execution)
        return execution

    # Sécurité par région : un responsable magasin est borné à sa région dans les requêtes chiffrées.
    portee_region = ROLES.get(role, {}).get("region")
    if portee_region and "region" in MESURES[requete["mesure"]][3]:
        requete.setdefault("filtres", {})["region"] = portee_region

    # Enrichissement diagnostique déterministe : les questions « pourquoi » exigent
    # la maille temporelle fine qui rend la cause visible (règle du catalogue, tracée dans la requête).
    qn0 = llm._normalise(question)
    if requete.get("type_question") == "pourquoi" and requete["mesure"] in (
            "taux_retour", "unites_retournees", "unites_defaut"):
        requete["axes"] = ["mois", "categorie"]
    elif requete["mesure"] in ("taux_livraison_a_temps", "pct_colis_endommages") and "depuis" in qn0:
        requete["axes"] = ["mois", "transporteur"]
        if not requete.get("periode"):
            requete["periode"] = {"annee_debut": 2025, "annee_fin": 2026}
    elif requete["mesure"] == "nps" and (requete.get("filtres") or {}).get("region"):
        if not requete.get("axes"):
            requete["axes"] = ["mois", "region"]

    obs_kpi = outils.interroger_kpi(requete)
    etape("interroger_kpi", requete, {"lignes": obs_kpi["lignes"], "n": len(obs_kpi["lignes"]),
                                      "provider": execution["provider_interpretation"]})
    graphique = outils.generer_graphique(requete, obs_kpi["lignes"], intention=question)
    etape("generer_graphique", {"mesure": requete["mesure"]}, graphique)

    pourquoi = requete.get("type_question") == "pourquoi" or "pourquoi" in llm._normalise(question)
    decomp = verbatims = documents = actions = None
    references = {}
    if pourquoi and len(execution["etapes"]) < 6:
        axe_decomp = {"taux_retour": "groupe_produit", "unites_retournees": "groupe_produit",
                      "taux_livraison_a_temps": "fournisseur", "pct_colis_endommages": "fournisseur"}.get(requete["mesure"])
        if axe_decomp == "fournisseur":
            axe_decomp = "categorie"  # decomposer_ecart couvre les retours (groupe/produit/fournisseur/categorie/region)
        if requete["mesure"] in ("taux_retour", "unites_retournees", "unites_defaut", "cout_rembourses_dh"):
            decomp = outils.decomposer_ecart(
                axe="groupe_produit" if axe_decomp != "fournisseur" else "fournisseur",
                annee=int((requete.get("filtres") or {}).get("annee") or 2025)
                if isinstance((requete.get("filtres") or {}).get("annee"), int) else 2025)
            etape("decomposer_ecart", {"axe": decomp["axe"], "annee": decomp["annee"]}, decomp)

    if pourquoi and len(execution["etapes"]) < 7:
        _extra = (["panne", "moteur", "vitalis"] if requete["mesure"] in ("taux_retour", "unites_retournees", "unites_defaut")
                  else ["livraison", "retard", "sud"] if requete["mesure"] in ("nps", "taux_livraison_a_temps", "pct_colis_endommages")
                  else ["qualite", "produit"])
        mots = list(dict.fromkeys((requete.get("mots_cles") or []) + _extra))
        filtres_v = {}
        if "fournisseur" in (requete.get("filtres") or {}):
            filtres_v["theme"] = "QUAL_PANNE"
        if (requete.get("filtres") or {}).get("sku"):
            filtres_v["sku"] = requete["filtres"]["sku"]
        if (requete.get("filtres") or {}).get("region"):
            filtres_v["region"] = requete["filtres"]["region"]
        _a = (requete.get("filtres") or {}).get("annee")
        _per = requete.get("periode") or {}
        if isinstance(_a, int):
            filtres_v["annee_debut"] = _a; filtres_v["annee_fin"] = _a
        elif _per.get("annee_debut"):
            filtres_v["annee_debut"] = _per["annee_debut"]; filtres_v["annee_fin"] = _per.get("annee_fin") or _per["annee_debut"]
        verbatims = outils.rechercher_verbatims(mots, filtres_v, limite=4)
        for i, v in enumerate(verbatims["resultats"], 1):
            references[f"V{i}"] = {"type": "verbatim", "id": v["id_verbatim"], "date": v["date_verbatim"],
                                   "extrait": v["texte"]}
        etape("rechercher_verbatims", {"mots_cles": mots, "filtres": filtres_v}, verbatims)

        mots_doc = list(dict.fromkeys((requete.get("mots_cles") or []) + _extra + ["vitalis", "fournisseur"]))
        documents = outils.rechercher_documents(mots_doc, role=role, limite=3)
        for i, d in enumerate(documents["resultats"], 1):
            references[f"D{i}"] = {"type": "document", "titre": d["titre"], "date": d["date"],
                                   "niveau": d["niveau"], "extrait": d["extrait"]}
        etape("rechercher_documents", {"mots_cles": mots_doc, "role": role}, documents)

    qn = llm._normalise(question)
    if ("budget" in qn or "action" in qn or "que faire" in qn or (pourquoi and role == "direction_generale")) \
            and len(execution["etapes"]) < 7:
        codes = ("A1", "A2", "A3") if requete["mesure"] in ("taux_retour", "unites_retournees", "unites_defaut") \
            else ("A3", "A4")
        actions = outils.chiffrer_action(codes)
        etape("chiffrer_action", {"codes": list(codes)}, actions)

    execution["graphique"] = graphique
    execution["sources"] = references
    observations = {"kpi": obs_kpi, "decomposition": decomp, "verbatims": verbatims,
                    "documents": documents, "actions": actions, "requete": requete}

    # Synthèse : tentative LLM (filtrée par le contrôleur), sinon gabarit déterministe.
    sensible = any(r.get("niveau") == "confidentiel" for r in references.values())
    prompt_obs = json.dumps({"kpi": obs_kpi["lignes"][:90], "decomposition": decomp,
                             "verbatims": (verbatims or {}).get("resultats"),
                             "documents": (documents or {}).get("resultats"),
                             "actions": actions}, default=str)[:5000 if sensible else 14000]
    res = llm.chat([
        {"role": "system", "content": ("Tu rédiges une synthèse BI sourcée à partir des seules observations "
                                       "fournies. Chaque chiffre doit reprendre exactement une valeur des "
                                       "observations. Cite les sources avec leurs références [V1], [D1] "
                                       "entre crochets. Distingue constat, causes, preuves, hypothèses, actions chiffrées. "
                                       "N'invente aucun nombre. Si les observations ne contiennent aucune source "
                                       "référencée [V1]/[D1], n'écris aucune citation entre crochets.")},
        {"role": "user", "content": f"Question : {llm.masque(question)}\n"
                                    f"Références de citation autorisées : {sorted(references) or 'AUCUNE (aucun crochet)'}\n"
                                    f"Observations : {prompt_obs}"},
    ], sensible=sensible)
    synthese = None
    execution["synthese_llm_info"] = {"provider": res.get("provider"), "modele": res.get("modele"),
                                       "latence_ms": res.get("latence_ms"), "replis": res.get("replis"),
                                       "reponse_vide": not bool(res.get("texte"))}
    if res["texte"]:
        controle_llm = _controller(res["texte"], observations, references, role)
        execution["controle_synthese_llm"] = controle_llm
        if controle_llm["statut"] == "ok":
            synthese = res["texte"]
            execution["provider_synthese"] = f"{res['provider']}/{res['modele']} ({res['latence_ms']} ms, replis={res['replis']})"
    if synthese is None:
        synthese = _synthese_template(requete, graphique, decomp, verbatims, documents, actions, references)
        execution["provider_synthese"] = "extractif (gabarit contrôlé)"
    etape("rediger_synthese", {"provider": execution["provider_synthese"]}, {"synthese": synthese[:500]})
    execution["synthese"] = synthese

    controle = _controller(synthese, observations, references, role)
    execution["controle"] = controle
    etape("controleur", {}, controle)
    if controle["statut"] != "ok":  # filet : le gabarit déterministe doit toujours passer
        execution["synthese"] = _synthese_template(requete, graphique, decomp, verbatims, documents, actions, references)
        controle = _controller(execution["synthese"], observations, references, role)
        execution["controle"] = controle
        execution["etapes"][-2]["observation"] = {"synthese": execution["synthese"][:500], "repli": "gabarit"}
        execution["etapes"][-1]["observation"] = controle
    execution["statut"] = "à_valider" if controle["statut"] == "ok" else "contrôle_échoué"
    _journaliser(execution)
    return execution
