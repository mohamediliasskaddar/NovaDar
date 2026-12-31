# Lot 5 — Restitution BI et pilotage de la performance

## 1. Couche sémantique (définitions uniques, `dwh/models/semantique/`)

Chaque mesure est définie **une seule fois** ; cubes (lot 4), tableaux de bord
et futur assistant (lot 7) lisent ces vues et rien d'autre.

| Vue | Contenu |
|---|---|
| `v_fiche_kpi` | Catalogue des 8 KPI : définition, formule, cible, seuil, responsable, avancé/retardé, perspective Balanced Scorecard |
| `v_kpi_retours` | KPI-01/08 : ventes/retours/défaut/remboursé par mois × produit × fournisseur × canal × région (taux = Σ/Σ) |
| `v_kpi_livraison` | KPI-04 : colis/à-temps/endommagés par mois de commande × transporteur × région × canal |
| `v_kpi_nps` | KPI-02 : réponses/promoteurs/passifs/détracteurs par mois × région × canal × segment (NPS calculé à la lecture) |
| `v_kpi_avis` | KPI-03 : notes converties /5 par mois × catégorie × source |
| `v_kpi_avis_themes` | Avis pondérés par thème (pont) par mois × catégorie |
| `v_kpi_alertes_panne` | KPI-06 : part « panne » des avis négatifs, fenêtre 4 semaines glissantes par produit (provisoire : annotations qualité, remplacé au lot 6) |
| `v_kpi_tickets` | KPI-05/07 : ouverts/clos, délai médian, satisfaction par mois × catégorie × canal |
| `v_kpi_strategique` | Vue annuelle des 8 KPI pour les cartes de la DG |
| `v_avis_negatifs_recents` | Opérationnel : avis négatifs récents, texte **masqué** |
| `mv_vente_mois_categorie`, `mv_livraison_mois_transporteur` | Agrégats matérialisés du lot 4 |
| `v_publication` | Date de dernière publication (affichée en en-tête) |

## 2. Architecture BI en cinq couches

1. **Sources** — fichiers ERP/CRM/transporteurs/avis/tickets/documents (externes, figés).
2. **Intégration** — ingestion contrôlée (SHA-256, volumes, forçages tracés) → bronze Parquet → `raw`.
3. **Entrepôt** — constellation `or` (dbt argent→or, SCD2, pont pondéré), publication atomique.
4. **Modèle analytique** — couche sémantique `semantique.v_*` : définitions uniques des mesures, hiérarchies (via les dimensions conformes), sécurité par région.
5. **Restitution** — application `bi/app.py` (rôle `bi_lecteur`, lecture sémantique seule) + futur assistant qui lira le même catalogue.

Choix d'outil de restitution : **Streamlit + Plotly**, suivant le précédent du
projet corrigé de référence (`bi/app.py` y joue le même rôle) et pour partager
une seule interface avec l'assistant du lot 7 en développement solo. Les vues
`semantique.v_*` sont des tables/vues SQL standards : brancher Superset ou
Metabase (alternative prévue par le sujet sous Linux) ne changerait aucune
définition, seulement la couche d'affichage.

## 3. Les trois tableaux de bord (`bi/app.py`, testés par AppTest)

- **Stratégique (DG)** : 7 cartes KPI 2025 avec variation vs 2024, cible, seuil et
  statut ALERTE/OK — taux de retour **6,77 % ALERTE** (cible < 5,5 %), NPS 36,55,
  note 3,67, livraison à temps 90,06 %, délai médian 37,18 h, tickets/100 cmd 9,42
  ALERTE, coût remboursé 8 804 DH/100 u. ALERTE ; KPI-06 affiché « provisoire (lot 6) ».
  Deux courbes : taux mensuel par catégorie, NPS mensuel par région.
  Bloc « points d'attention » : catégorie = petit électroménager, région = Sud —
  le test des 30 secondes (voir §5).
- **Tactique** : top 10 produits par taux de retour 2025 ; taux par fournisseur
  versionné (F07 20,9 %) ; livraison à temps Sud S2 2025 par transporteur
  (seuil contractuel 90 % rappelé) ; thèmes des avis négatifs (pont pondéré,
  annotations qualité — provisoire lot 6).
- **Opérationnel** : bandeau de rupture de série tickets 02/02/2026 ; tickets des
  derniers mois ; alertes « panne » par produit (KPI-06 provisoire) ; 20 avis
  négatifs récents à traiter (texte masqué).
- **Fiches KPI** : les 8 fiches du catalogue sémantique, une par carte.

Chaque carte affiche sa cible et son seuil (infobulle + statut) et renvoie à sa
fiche ; la date de publication est en en-tête de chaque page.

## 4. Balanced Scorecard et avancé/retardé

| Perspective | KPI retardés | KPI avancés |
|---|---|---|
| Financière | KPI-08 coût des remboursements | — |
| Clients | KPI-01 taux de retour, KPI-02 NPS, KPI-03 note avis | — |
| Processus internes | KPI-04 livraison à temps, KPI-05 délai tickets | KPI-06 avis négatifs « panne » (4 sem.), KPI-07 tickets/100 commandes |
| Apprentissage | part des verbatims classés (lot 6), actions correctives menées (suivi de la note DG) | dérive PSI (lot 6) |

## 5. Sécurité par région et moindre privilège (testés)

- Rôles PostgreSQL régionaux `resp_sud/nord/centre/fes_meknes/oriental`, chacun
  avec un GRANT SELECT sur **sa seule vue** `semantique.v_secure_livraison_<region>`
  (et l'USAGE du schéma, reposé à chaque bascule atomique).
- `tests/test_droits.py` (connexions réelles, `captures/log_tests_droits.txt` = OK) :
  `resp_sud` lit 100 lignes 100 % Sud ; refusé sur la vue Nord et sur la vue
  générale ; `bi_lecteur` lit toute la sémantique mais **pas** `or.fait_vente`.
- L'application BI se connecte en `bi_lecteur` ; elle ne reçoit aucun droit d'écriture.

## 6. Acceptation du lot 5

- [x] Test des 30 secondes : la page stratégique affiche en un coup d'œil deux
  alertes (retour, tickets), la catégorie (petit électroménager) et la région (Sud)
  dans le bloc « points d'attention » — vérifié par `tests/test_bi_app.py`
  (les 4 pages rendent sans exception, KPI-01 2025 = 6,77 % présent dans les cartes).
- [x] Cohérence des chiffres : les cartes lisent `v_kpi_strategique`, elle-même
  construite sur les mêmes faits que les cubes du lot 4 — mêmes valeurs
  (6,77 % / 36,55 / 3,67 / 90,06 %…), aucun recalcul divergent.
- [x] Sécurité par région prouvée en base (§5) ; date de mise à jour affichée ;
  chaque carte renvoie à sa fiche (§3).

Limites assumées (lot 6) : KPI-06 et les thèmes de Q8 reposent sur les annotations
qualité (échantillon pré-2025) et sont marqués « provisoires » dans l'application ;
le classifieur les alimentera sur tous les avis sans changer les définitions.

Prochaine étape : **lot 6** — intelligence textuelle en production (classifieur de
thèmes multi-label + polarité, API FastAPI, MLflow, dérive PSI, fiche du modèle).
