# Lot 4 — Équivalents MDX / DAX (2 analyses traduites)

L'architecture livrée est ROLAP (SQL). Conformément au sujet, deux analyses du
catalogue sont traduites dans les langages des cubes MOLAP usuels, avec les
mêmes définitions de mesures (ratio après agrégation, NPS par composantes).

## Analyse A01 — Taux de retour par catégorie et année

**DAX** (mesures Power BI sur un modèle importé de la constellation) :

```dax
Unités vendues :=
SUMX ( f_vente, f_vente[quantite] )                       -- Σ au niveau demandé

Unités retournées :=
SUMX ( f_retour, f_retour[quantite_retournee] )           -- rattachées à la date de vente

Taux de retour :=
DIVIDE ( [Unités retournées], [Unités vendues] )          -- ratio APRES agrégation
```

**MDX** (requête sur le cube, axes Catégorie × Année) :

```mdx
SELECT
  NON EMPTY {
    [Measures].[Taux de retour]
  } ON COLUMNS,
  NON EMPTY
    CrossJoin(
      [Produit].[Categorie].[Categorie].MEMBERS,
      [Date Vente].[Annee].[Annee].MEMBERS
    ) ON ROWS
FROM [Cube Ventes Retours]
WHERE [Measures].[Taux de retour] IS NOT NULL
```

## Analyse A07/A14 — NPS par région et par population de commandes

**DAX** :

```dax
Réponses := COUNTROWS ( f_reponse_nps )

Promoteurs := CALCULATE ( COUNTROWS ( f_reponse_nps ), f_reponse_nps[est_promoteur] = 1 )
Détracteurs := CALCULATE ( COUNTROWS ( f_reponse_nps ), f_reponse_nps[est_detracteur] = 1 )

NPS :=
VAR p = [Promoteurs]
VAR d = [Détracteurs]
VAR n = [Réponses]
RETURN DIVIDE ( p - d, n ) * 100
-- NB : jamais AVERAGE(score nps) ; jamais la moyenne des NPS régionaux.
```

**MDX** :

```mdx
SELECT
  { [Measures].[NPS] } ON COLUMNS,
  { [Geographie].[Region].[Region].MEMBERS } ON ROWS
FROM [Cube Satisfaction]
WHERE ( [Date Reponse].[Annee].&[2025] )
```

Lecture : dans les deux langages, le taux et le NPS sont des mesures calculées
sur les composantes sommées au niveau courant — exactement la règle SQL du
catalogue (`A01`, `A07`, `A14`), donc les trois implémentations convergent.
