# Lot 4 — Cubes et analyses OLAP

Catalogue exécutable : `bi/olap/a01…a14.sql`, résultats capturés dans
`captures/olap_resultats.txt` (14 analyses, 0 erreur). Définitions des cubes :
`bi/olap/cubes_et_mesures.md`. Architecture **ROLAP** PostgreSQL ; agrégats
matérialisés `semantique.mv_vente_mois_categorie` (250 lignes) et
`semantique.mv_livraison_mois_transporteur` (350 lignes), reconstruits à chaque
publication atomique. Équivalents MDX/DAX : `bi/olap/equivalents_mdx_dax.md`.

## 1. Diagnostic en six opérations (chaque étape répond à la précédente)

1. **Roll-up (enseigne)** — `A01` : taux de retour 2025 = **6,77 %** (6 915 /
   102 195) contre **5,24 %** en 2024, soit **+1,5 pt**. La hausse est réelle et globale.
2. **Drill-down catégories** — `A01` : seul le **petit électroménager** décroche
   (**4,64 % → 8,62 %**, +4 pts) ; les autres catégories sont stables
   (Maison 7,30→7,66 %, Téléphonie 5,44→5,52 %, Informatique 5,44→5,46 %,
   Gros électro 2,71→3,41 %). La cause est dans une catégorie.
3. **Drill-down produits** — `A02` (RANK, ≥ 200 unités vendues en 2025) :
   **Blender Vitalis 800 Pro 21,4 %**, **Blender Vitalis 600 21,3 %**,
   **Hachoir Vitalis 300 11,2 %** — les 3 premiers produits sont la gamme Vitalis,
   très majoritairement pour défaut (taux de défaut 18,5 % / 17,8 % / 7,8 %).
4. **Dice sur la version du fournisseur (SCD2)** — `A03` : en 2025, le fournisseur
   **F07 est à 20,9 %** (1 670 / 7 993) contre 5,0–6,0 % pour tous les autres.
   Sans la SCD2, ce contraste disparaîtrait (les ventes F03 seraient réattribuées à F07).
5. **Pivot motif × mois** — `A04` + `A08` (LAG) : le motif **défectueux du petit
   électroménager passe de 32 unités en janvier à 157 en mars 2025** (×5 en un mois) ;
   le taux mensuel de la catégorie passe de **4,12 % (janv.) à 9,01 % (mars)**.
   Le calendrier désigne le changement de fournisseur du **01/03/2025**.
6. **Drill-through** — `A05` : des lignes de retour pour défaut de la gamme Vitalis F07,
   **1 603 unités** ; et la population vendue non retournée sous F07 = **7 489 unités**
   (Blenders 600/800 + Hachoir 300) — la population d'un éventuel échange proactif.
   Extrait : `RT711967 / CMD250170756 / PEM-BLD-600 / vendu 01/03/2025, retourné 04/03/2025`.

### Décomposition de l'écart (`A13`)
Hausse totale des unités retournées : **+2 087** (4 828 → 6 915), soldée sans résidu :
effet volume **+525** (les ventes croissent de 10,9 % à taux 2024 constant) +
effet taux Gamme Vitalis **+1 280,1 (61 % de la hausse)** + effet taux autres produits
**+282,4**. (L'exemple du sujet arrondit volume/taux-autres à +516/+291 selon
l'allocation du volume entre groupes ; la part Vitalis — celle qui décide — est identique.)

## 2. Drill-across Livraison × Satisfaction

`A06` (S2 2025, semestre de la **date de commande**, commandes livrées) :

| Transporteur | Colis | À temps | Endommagés | NPS des commandes livrées |
|---|---|---|---|---|
| **SahelLog** | 5 150 | **70,9 %** (seuil contractuel : 90 %) | **4,7 %** | 10,2 |
| AtlasExpress | 8 494 | 90,7 % | 1,2 % | 34,7 |
| RapidColis | 9 964 | 94,7 % | 0,9 % | 37,5 |

- La **livraison à temps du Sud** (zone SahelLog) est tombée à **70,9 % au S2 2025**
  — exactement le repère. Deuxième cause, logistique celle-ci.
- `A07` : **NPS Sud 32,6 (2024) → 21,2 (2025)**, quand les autres régions perdent
  1 à 4 points. `A14` : **NPS des commandes Vitalis F07 = 17,5** contre **38,7**
  pour les autres commandes en 2025 — les deux causes se lisent aussi dans le NPS.

## 3. Catalogue des analyses (`bi/olap/`)

| # | Analyse | Technique | Résultat clé / interprétation |
|---|---|---|---|
| A01 | Taux par année × catégorie | ROLLUP | Seul le petit électro décroche (+4 pts) |
| A02 | Rang des produits ≥ 200 u. | RANK | Les 3 Vitalis en tête, très loin devant |
| A03 | Taux par fournisseur versionné | DICE + SCD2 | F07 20,9 % vs 5–6 % |
| A04 | Motif × mois (petit électro) | PIVOT | DEF ×5 entre janv. et mars 2025 |
| A05 | Lignes de retour DEF Vitalis F07 | DRILL-THROUGH | 1 603 unités ; 7 489 non retournées |
| A06 | Transporteur S2 2025 × NPS commandes | DRILL-ACROSS | SahelLog 70,9 % à temps, 4,7 % endommagés |
| A07 | NPS par région 2024/2025 | composantes | Sud 32,6 → 21,2 |
| A08 | Taux mensuel par catégorie | LAG | Petit électro 4,12 % → 9,01 % (janv.→mars) |
| A09 | Avis négatifs par thème × catégorie | GROUPING SETS + pont | Pondéré (Σ poids=1) ; thèmes 2025 au lot 6 |
| A10 | Ventes catégorie × canal × année | CUBE | Tous niveaux ; 365 228 unités au total |
| A11 | Tickets / 100 commandes mensuel | LAG (KPI-07) | 9,4 en 2025 (8,4 en 2024), pics sept./déc. |
| A12 | Note moyenne par catégorie × source | conversion /5 | PEM 3,78→3,56 ; EchoAvis visible dès 2026 |
| A13 | Décomposition volume/taux 2024→2025 | contre-factuel | Vitalis = 61 % de la hausse (+1 280 u.) |
| A14 | NPS commandes Vitalis F07 vs autres | DRILL-ACROSS | 17,5 vs 38,7 |

Chaque taux est un rapport de deux sommes **au niveau demandé** ; le NPS est
calculé depuis ses composantes à chaque niveau ; les thèmes passent par le pont
pondéré. Aucun chiffre du diagnostic n'est recalculé ailleurs : les requêtes du
catalogue *sont* les définitions, reprises telles quelles par la couche
sémantique (lot 5).

## 4. Acceptation du lot 4

- [x] Les six opérations + le drill-across retrouvent les repères (6,77 %/+1,5 pt ;
  PEM 8,62 % ; F07 20,9 % ; 1 603 ; 7 489 ; Sud 70,9 % S2 ; endommagés 4,7 %/0,9 % ;
  NPS Sud 21,2 ; NPS Vitalis F07 17,5).
- [x] Catalogue de 14 analyses ≥ 10, avec ROLLUP, CUBE, GROUPING SETS, LAG, RANK,
  pivot, drill-through, drill-across et table de pont ; ≥ 2 équivalents MDX/DAX.
- [x] Architecture OLAP choisie et justifiée (ROLAP), agrégats matérialisés publiés.
- [x] Couverture : Q1–Q9, Q11–Q13 du lot 1 sont répondus par le catalogue
  (Q10, délai médian tickets, se calcule depuis `fait_ticket` au lot 5 ;
  les thèmes 2025 de Q8/Q13 attendent le classifieur du lot 6).

Prochaine étape : **lot 5** — couche sémantique complète (catalogue fermé des
mesures), sécurité par région, 3 tableaux de bord (stratégique/tactique/opérationnel).
