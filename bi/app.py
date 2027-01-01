"""Lot 5 — Restitution BI NovaDar (Streamlit) : 3 tableaux de bord + fiches KPI.

Lit UNIQUEMENT la couche sémantique (semantique.v_*) avec le rôle bi_lecteur
(DSN : NOVADAR_DSN_BI, défaut = bi_lecteur local). Chaque carte KPI renvoie à
sa fiche (page « Fiches KPI », source v_fiche_kpi). Date de dernière publication
affichée en en-tête (v_publication).
"""
import os
import sys

# Streamlit ajoute le dossier du script (bi/) au sys.path, pas la racine du projet :
# sans cet ajout, les imports `assistant.*` échouent en conteneur (ModuleNotFoundError).
_RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _RACINE not in sys.path:
    sys.path.insert(0, _RACINE)

import pandas as pd
import plotly.express as px
import psycopg2
import streamlit as st

DSN = os.environ.get(
    "NOVADAR_DSN_BI",
    "host=localhost dbname=novadar user=bi_lecteur password=bi",
)


@st.cache_data(ttl=300)
def charger(sql, params=None):
    with psycopg2.connect(DSN) as c:
        return pd.read_sql(sql, c, params=params)


def statut(valeur, seuil, sens="taux_bas_meilleur"):
    if valeur is None or (isinstance(valeur, float) and pd.isna(valeur)):
        return "—"
    alerte = valeur > seuil if sens == "taux_bas_meilleur" else valeur < seuil
    return "ALERTE" if alerte else "OK"


st.set_page_config(page_title="NovaDar — Voix du Client", layout="wide")
st.title("NovaDar — Voix du Client")
pub = charger("select publie_le, date_donnees from semantique.v_publication")
if len(pub):
    st.caption(
        f"Données publiées le {pub.iloc[0]['publie_le']} · source : couche sémantique "
        f"(définitions uniques des KPI) · rôle de lecture : bi_lecteur"
    )

page = st.sidebar.radio(
    "Tableau de bord",
    ["Stratégique (DG)", "Tactique (Expérience client / Logistique)",
     "Opérationnel (Service client / Magasins)", "Assistant BI", "Fiches KPI"],
)

# ------------------------------------------------------------------ Stratégique
if page.startswith("Stratégique"):
    st.header("Pilotage stratégique — directrice générale")
    kpi = charger("select * from semantique.v_kpi_strategique order by annee")
    fiches = charger("select * from semantique.v_fiche_kpi").set_index("code")
    a25 = kpi[kpi.annee == 2025].iloc[0]
    a24 = kpi[kpi.annee == 2024].iloc[0]

    def carte(code, valeur, delta, suffixe="", seuil=None, sens="taux_bas_meilleur"):
        txt = f"{valeur:,.2f}{suffixe}" if isinstance(valeur, float) else str(valeur)
        st.metric(f"{fiches.loc[code, 'nom']} [{code}]", txt,
                  delta=f"{delta:+,.2f}{suffixe}" if delta is not None else None,
                  help=f"Cible : {fiches.loc[code, 'cible']} · seuil : {fiches.loc[code, 'seuil_alerte']} · "
                       f"responsable : {fiches.loc[code, 'responsable']}")
        if seuil is not None:
            st.write(f"**{statut(valeur, seuil, sens)}** — cible {fiches.loc[code, 'cible']}")

    cols = st.columns(4)
    with cols[0]:
        carte("KPI-01", a25.taux_retour_pct, a25.taux_retour_pct - a24.taux_retour_pct, " %", 6.0)
    with cols[1]:
        carte("KPI-02", a25.nps, a25.nps - a24.nps, "", 35, "taux_haut_meilleur")
    with cols[2]:
        carte("KPI-03", a25.note_moyenne, a25.note_moyenne - a24.note_moyenne, "", 3.7, "taux_haut_meilleur")
    with cols[3]:
        carte("KPI-04", a25.pct_a_temps, a25.pct_a_temps - a24.pct_a_temps, " %", 90, "taux_haut_meilleur")
    cols = st.columns(4)
    with cols[0]:
        carte("KPI-05", a25.delai_median_h, a25.delai_median_h - a24.delai_median_h, " h", 40)
    with cols[1]:
        carte("KPI-07", a25.tickets_pour_100_cmd, a25.tickets_pour_100_cmd - a24.tickets_pour_100_cmd, "", 9.0)
    with cols[2]:
        carte("KPI-08", a25.cout_rembourse_par_100u, a25.cout_rembourse_par_100u - a24.cout_rembourse_par_100u, " DH", 7500)
    with cols[3]:
        kpi06 = charger(
            "select round(sum(avis_negatifs_panne_ponderes) * 100 / nullif(sum(avis_negatifs_ponderes),0),1) as pct "
            "from semantique.v_kpi_alertes_panne "
            "where semaine > (select max(semaine) - interval '4 weeks' from semantique.v_kpi_alertes_panne)")
        v06 = float(kpi06.iloc[0]["pct"]) if len(kpi06) and pd.notna(kpi06.iloc[0]["pct"]) else None
        carte("KPI-06", v06 if v06 is not None else 0.0, None, " % (4 sem.)", 25)

    ret = charger(
        "select mois, categorie, sum(unites_vendues) vendues, sum(unites_retournees) retours "
        "from semantique.v_kpi_retours group by 1,2 order by 1")
    ret["taux"] = ret.retours * 100 / ret.vendues
    st.plotly_chart(
        px.line(ret, x="mois", y="taux", color="categorie",
                title="Taux de retour mensuel par catégorie — seul le petit électroménager décroche en 2025"),
        use_container_width=True)

    nps = charger(
        "select mois, region, sum(reponses) reponses, sum(promoteurs) prom, sum(detracteurs) detr "
        "from semantique.v_kpi_nps group by 1,2 order by 1")
    nps["nps"] = (nps.prom - nps.detr) * 100 / nps.reponses
    st.plotly_chart(
        px.line(nps, x="mois", y="nps", color="region",
                title="NPS mensuel par région — le Sud décroche (21,2 en 2025)"),
        use_container_width=True)

    st.info(
        "Points d'attention (test des 30 secondes) : catégorie = petit électroménager "
        "(Vitalis F07, retour 22,9 % depuis mars 2025) ; région = Sud "
        "(livraison à temps SahelLog 70,9 % au S2 2025). Détail : pages Tactique et catalogue OLAP (lot 4)."
    )

# ------------------------------------------------------------------ Tactique
elif page.startswith("Tactique"):
    st.header("Pilotage tactique — expérience client, chefs de catégorie, logistique")
    prod = charger(
        "select sku, libelle, categorie, sum(unites_vendues) vendues, sum(unites_retournees) retours "
        "from semantique.v_kpi_retours where annee = 2025 "
        "group by 1,2,3 having sum(unites_vendues) >= 200 order by 3 desc")
    prod["taux"] = prod.retours * 100 / prod.vendues
    st.plotly_chart(
        px.bar(prod.head(10).iloc[::-1], x="taux", y="sku", orientation="h",
               title="Top 10 des produits par taux de retour 2025 (≥ 200 unités vendues)"),
        use_container_width=True)

    fourn = charger(
        "select code_fournisseur, sum(unites_vendues) vendues, sum(unites_retournees) retours "
        "from semantique.v_kpi_retours where annee = 2025 group by 1 order by 1")
    fourn["taux"] = fourn.retours * 100 / fourn.vendues
    st.plotly_chart(
        px.bar(fourn.sort_values("taux"), x="taux", y="code_fournisseur", orientation="h",
               title="Taux de retour 2025 par version de fournisseur (SCD2) — F07 = 20,9 %"),
        use_container_width=True)

    liv = charger(
        "select transporteur, sum(colis_livres) colis, sum(a_temps) a_temps "
        "from semantique.v_kpi_livraison where region = 'Sud' "
        "and mois_commande >= '2025-07-01' and mois_commande < '2026-01-01' group by 1")
    liv["pct"] = liv.a_temps * 100 / liv.colis
    st.plotly_chart(
        px.bar(liv, x="transporteur", y="pct",
               title="Livraison à temps — région Sud, commandes du S2 2025 (seuil contractuel 90 %)"),
        use_container_width=True)

    themes = charger(
        "select code_theme, sum(avis_negatifs_ponderes) ponderes from semantique.v_kpi_avis_themes "
        "group by 1 order by 2 desc")
    st.caption("Thèmes des avis négatifs : classifieur de thèmes (lot 6), pondérés par le pont.")
    st.plotly_chart(
        px.bar(themes, x="ponderes", y="code_theme", orientation="h",
               title="Avis négatifs pondérés par thème (table de pont)"),
        use_container_width=True)

# ------------------------------------------------------------------ Opérationnel
elif page.startswith("Opérationnel"):
    st.header("Opérationnel — service client et magasins")
    st.warning(
        "Rupture de série tickets à partir du 02/02/2026 : nouvel outil de support "
        "(descriptions tronquées, volume ~18 → ~6/jour) — ne pas lire comme une "
        "amélioration de la satisfaction. Validation tracée au lot 3."
    )
    tix = charger("select * from semantique.v_kpi_tickets order by mois desc limit 6")
    st.dataframe(tix, use_container_width=True)

    alertes = charger(
        "select semaine, sku, libelle, round(pct_panne_4sem_glissantes::numeric,1) as pct_panne_4sem "
        "from semantique.v_kpi_alertes_panne order by pct_panne_4sem desc nulls last limit 10")
    st.subheader("Alertes produits — avis négatifs « panne » (4 sem. glissantes, classifieur lot 6)")
    st.dataframe(alertes, use_container_width=True)

    recents = charger(
        "select date_avis, sku, libelle, note_sur5, region, left(texte_masque, 160) as texte "
        "from semantique.v_avis_negatifs_recents limit 20")
    st.subheader("Avis négatifs récents à traiter (textes masqués)")
    st.dataframe(recents, use_container_width=True)

# ------------------------------------------------------------------ Assistant BI
elif page == "Assistant BI":
    st.header("Assistant BI conversationnel (agent supervisé, lot 7)")
    st.caption("Le LLM interprète la question (JSON sémantique validé, catalogue fermé) — "
               "il n'écrit jamais de SQL et ne calcule aucun chiffre. Synthèse contrôlée "
               "automatiquement puis soumise à validation humaine.")
    role = st.selectbox("Rôle (droits documentaires et portée régionale)",
                        ["direction_generale", "resp_achat_qualite", "resp_logistique",
                         "resp_experience", "resp_magasin", "resp_magasin_sud"])
    question = st.text_input("Votre question",
                             placeholder="Pourquoi le taux de retour a-t-il augmenté en 2025 ?")
    if st.button("Poser la question") and question.strip():
        with st.spinner("Agent au travail (outils lecture seule journalisés)…"):
            from assistant.agent import executer
            st.session_state["execution"] = executer(question, role=role)
    ex = st.session_state.get("execution")
    if ex:
        st.write(f"**Statut** : {ex['statut']} · interprétation : {ex.get('provider_interpretation')} · "
                 f"synthèse : {ex.get('provider_synthese')} · contrôle : {ex.get('controle')}")
        graphique = ex.get("graphique") or {}
        donnees = graphique.get("donnees") or []
        if donnees and graphique.get("type") != "valeur":
            df = pd.DataFrame(donnees)
            cols = [c for c in df.columns if c != "valeur"]
            if "valeur" in df and cols:
                if graphique["type"] == "courbe":
                    fig = px.line(df, x=cols[0], y="valeur",
                                  color=cols[1] if len(cols) > 1 else None,
                                  title=graphique.get("titre", ""))
                else:
                    fig = px.bar(df, x=cols[0], y="valeur",
                                 color=cols[1] if len(cols) > 1 else None,
                                 title=graphique.get("titre", ""))
                st.plotly_chart(fig, use_container_width=True)
        st.markdown(ex.get("synthese", ""))
        with st.expander("Sources citées"):
            for ref_id, source in (ex.get("sources") or {}).items():
                st.write(f"[{ref_id}] {source}")
        with st.expander("Trace de l'agent (étapes journalisées)"):
            st.dataframe(pd.DataFrame(
                [{"étape": e["n"], "outil": e["outil"]} for e in ex["etapes"]]),
                use_container_width=True)
        if ex["statut"] == "à_valider":
            if st.button("Valider la note (décision humaine)"):
                from assistant.agent import valider_humaine
                valider_humaine(ex["id_execution"], "validée par l'utilisateur de la démo")
                st.success("Décision humaine enregistrée dans audit.journal_agent.")

# ------------------------------------------------------------------ Fiches KPI
else:
    st.header("Fiches des indicateurs (source unique : v_fiche_kpi)")
    fiches = charger("select * from semantique.v_fiche_kpi order by code")
    for _, f in fiches.iterrows():
        with st.expander(f"{f.code} — {f.nom} ({f.type_avance_retarde}, {f.perspective_bsc})"):
            st.write(f"**Définition** : {f.definition}")
            st.write(f"**Cible** : {f.cible} · **Seuil d'alerte** : {f.seuil_alerte}")
            st.write(f"**Responsable** : {f.responsable}")
