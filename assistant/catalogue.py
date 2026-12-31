"""Lot 7 — Catalogue sémantique fermé (source unique compilée depuis le lot 5).

Le LLM ne produit que des noms de ce catalogue ; le code compile le SQL.
Toute mesure/axe/filtre hors catalogue est rejeté (demande de précision).
"""
from pydantic import BaseModel, Field


class RequeteSemantique(BaseModel):
    mesure: str
    axes: list[str] = Field(default_factory=list)
    filtres: dict = Field(default_factory=dict)
    periode: dict = Field(default_factory=dict)  # {"annee_debut": int, "annee_fin": int}
    comparaison: str | None = None               # ex. "annee_precedente"
    type_graphique: str | None = None            # courbe | barres | barres_100 | nuage | valeur
    type_question: str = "kpi"                   # kpi | pourquoi | ambiguë | refus
    mots_cles: list[str] = Field(default_factory=list)


# mesure -> (vue, expression d'agrégation, axes {logique: colonne}, filtres {logique: colonne}, unité)
MESURES = {
    "taux_retour": ("v_kpi_retours",
                    "sum(unites_retournees) * 100.0 / nullif(sum(unites_vendues), 0)",
                    {"mois": "mois", "annee": "annee", "categorie": "categorie", "produit": "sku",
                     "fournisseur": "code_fournisseur", "canal": "canal", "region": "region"},
                    {"annee": "annee", "categorie": "categorie", "produit": "sku", "sku": "sku",
                     "fournisseur": "code_fournisseur", "canal": "canal", "region": "region"}, "%"),
    "unites_vendues": ("v_kpi_retours", "sum(unites_vendues)",
                       {"mois": "mois", "annee": "annee", "categorie": "categorie", "produit": "sku",
                        "fournisseur": "code_fournisseur", "canal": "canal", "region": "region"},
                       {"annee": "annee", "categorie": "categorie", "produit": "sku", "sku": "sku",
                        "fournisseur": "code_fournisseur", "canal": "canal", "region": "region"}, "unités"),
    "unites_retournees": ("v_kpi_retours", "sum(unites_retournees)",
                          {"mois": "mois", "annee": "annee", "categorie": "categorie", "produit": "sku",
                           "fournisseur": "code_fournisseur", "canal": "canal", "region": "region"},
                          {"annee": "annee", "categorie": "categorie", "produit": "sku", "sku": "sku",
                           "fournisseur": "code_fournisseur", "canal": "canal", "region": "region"}, "unités"),
    "unites_defaut": ("v_kpi_retours", "sum(unites_defaut)",
                      {"mois": "mois", "annee": "annee", "categorie": "categorie", "produit": "sku",
                       "fournisseur": "code_fournisseur"},
                      {"annee": "annee", "categorie": "categorie", "produit": "sku", "sku": "sku",
                       "fournisseur": "code_fournisseur"}, "unités"),
    "cout_rembourses_dh": ("v_kpi_retours", "sum(montant_rembourse_dh)",
                           {"mois": "mois", "annee": "annee", "categorie": "categorie", "produit": "sku",
                            "fournisseur": "code_fournisseur", "region": "region"},
                           {"annee": "annee", "categorie": "categorie", "produit": "sku", "sku": "sku",
                            "fournisseur": "code_fournisseur", "region": "region"}, "DH"),
    "nps": ("v_kpi_nps",
            "(sum(promoteurs) - sum(detracteurs)) * 100.0 / nullif(sum(reponses), 0)",
            {"mois": "mois", "annee": "annee", "region": "region", "canal": "canal", "segment": "segment_fidelite"},
            {"annee": "annee", "region": "region", "canal": "canal", "segment": "segment_fidelite"}, "points"),
    "note_moyenne_avis": ("v_kpi_avis",
                          "sum(note_moyenne * nb_avis) / nullif(sum(nb_avis), 0)",
                          {"mois": "mois", "annee": "annee", "categorie": "categorie", "source": "source"},
                          {"annee": "annee", "categorie": "categorie", "source": "source"}, "/5"),
    "taux_livraison_a_temps": ("v_kpi_livraison",
                               "sum(a_temps) * 100.0 / nullif(sum(colis_livres), 0)",
                               {"mois": "mois_commande", "annee": "annee", "transporteur": "transporteur",
                                "region": "region", "canal": "canal"},
                               {"annee": "annee", "transporteur": "transporteur", "region": "region",
                                "canal": "canal"}, "%"),
    "pct_colis_endommages": ("v_kpi_livraison",
                             "sum(endommages) * 100.0 / nullif(sum(colis_livres), 0)",
                             {"mois": "mois_commande", "annee": "annee", "transporteur": "transporteur",
                              "region": "region", "canal": "canal"},
                             {"annee": "annee", "transporteur": "transporteur", "region": "region",
                              "canal": "canal"}, "%"),
    "tickets_pour_100_cmd": ("v_kpi_strategique", "max(tickets_pour_100_cmd)",
                             {"annee": "annee"}, {"annee": "annee"}, "tickets / 100 commandes"),
    "delai_median_tickets": ("v_kpi_tickets",
                             "sum(delai_median_h * tickets_clos) / nullif(sum(tickets_clos), 0)",
                             {"mois": "mois", "annee": "annee", "categorie": "categorie", "canal": "canal"},
                             {"annee": "annee", "categorie": "categorie", "canal": "canal"}, "heures (médiane)"),
    "pct_avis_negatifs_panne": ("v_kpi_alertes_panne",
                                "sum(avis_negatifs_panne_ponderes) * 100.0 / nullif(sum(avis_negatifs_ponderes), 0)",
                                {"semaine": "semaine", "produit": "sku"},
                                {"produit": "sku", "sku": "sku"}, "%"),
    "avis_negatifs_par_theme": ("v_kpi_avis_themes", "sum(avis_negatifs_ponderes)",
                                {"mois": "mois", "annee": "annee", "categorie": "categorie", "theme": "code_theme"},
                                {"annee": "annee", "categorie": "categorie", "theme": "code_theme"}, "avis pondérés"),
}

# Droits documentaires par rôle (filtrage AVANT recherche). Confidentiel = jamais vers le cloud.
ROLES = {
    "direction_generale": {"niveaux": ["public", "interne", "confidentiel"], "region": None,
                           "docs_confidentiels": None},  # None = tous
    "resp_achat_qualite": {"niveaux": ["public", "interne", "confidentiel"], "region": None,
                           "docs_confidentiels": None},
    "resp_logistique": {"niveaux": ["public", "interne", "confidentiel"], "region": None,
                        "docs_confidentiels": ["avenant_contrat_sahellog.md"]},
    "resp_experience": {"niveaux": ["public", "interne"], "region": None, "docs_confidentiels": []},
    "resp_magasin": {"niveaux": ["public"], "region": None, "docs_confidentiels": []},
    "resp_magasin_sud": {"niveaux": ["public"], "region": "Sud", "docs_confidentiels": []},
}
