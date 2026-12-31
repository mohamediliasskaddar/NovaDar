# Lot 2 — Analyse et modélisation dimensionnelle de l'entrepôt

> Modèle physique exécutable : **`dwh/ddl_or.sql`** (validé sur PostgreSQL 16 :
> 19 tables, 40 FK, membres « Inconnu » — base de test jetée après vérification).
> Entrées : matrice des besoins (`rapport/lot1_besoins_gouvernance.md`, Q1–Q14),
> définitions arbitrées du lot 1. Aucune table n'est chargée avant cette revue ;
> le chargement (dbt) est le lot 3.

## 1. Fiches de modélisation par processus (4 étapes de Kimball)

Règle non négociable : **le grain se déclare avant tout le reste**, et on ne
descend jamais en dessous. Typologie : `A` = additif, `SA` = semi-additif,
`NA` = non additif (on stocke les composantes, le ratio est calculé au niveau
d'analyse demandé — jamais l'inverse).

### 1.1 Ventes — `fait_vente` (transactionnelle)
1. Processus : lignes de commande des 3 canaux (web, appli, magasin).
2. **Grain : une ligne = une ligne de commande** (`id_commande` + `num_ligne`, grain dégénéré = commande).
3. Dimensions au grain : Date(vente), Produit, Client, Géographie (livraison), Canal.
4. Faits : `quantite` (A), `montant_net` (A, DH), `prix_unitaire`/`remise_pct` (attributs de mesure, NA — jamais sommés).

### 1.2 Retours — `fait_retour` (transactionnelle)
1. Processus : retours de produits vendus (remboursements, motifs).
2. **Grain : une ligne = un retour** (`id_retour`), rattaché à sa ligne de vente d'origine.
3. Dimensions : Date(retour) **et Date(vente)** (dimension à rôles multiples — le taux se rattache à la vente, lot 1), Produit, Client, Géographie, Canal, Motif.
4. Faits : `quantite_retournee` (A), `quantite_defaut` (A, = quantité si motif `DEF` sinon 0), `montant_rembourse` (A).

### 1.3 Livraisons — `fait_livraison` (instantané cumulatif)
1. Processus : expédition → livraison par les transporteurs.
2. **Grain : une ligne = une commande** (suivi de son cycle de vie).
3. Dimensions : Date(expédition), Date(promise), Date(livraison) — rôles multiples ; Transporteur, Géographie, Canal, Client.
4. Faits : `est_livree`, `est_a_temps` (livrée ≤ promise), `est_endommage` (A, indicateurs 0/1) ; `delai_livraison_jours` (NA : moyenne/médiane dérivées).

### 1.4 Avis clients — `fait_avis` (transactionnelle) + thèmes
1. Processus : avis post-achat (site, EchoAvis).
2. **Grain : une ligne = un avis.**
3. Dimensions : Date(avis), Produit, Client, Géographie (via commande), Source d'avis ; commande dégénérée.
4. Faits : `note_sur5` (composante NA : Σ/COUNT au niveau demandé), `est_negatif` (A, note ≤ 2), `a_texte` (A).
   Les thèmes (plusieurs par avis) vivent dans `fait_theme_verbatim` (§3), pas dans ce fait.

### 1.5 Enquêtes NPS — `fait_reponse_nps` (transactionnelle)
1. Processus : réponses à l'enquête « recommanderiez-vous NovaDar ? » (score 0–10 + verbatim).
2. **Grain : une ligne = une réponse.**
3. Dimensions : Date(réponse), Client, Géographie, Canal ; commande dégénérée (clé du drill-across Q7).
4. Faits : `score` (stocké pour drill-through, **jamais moyenné**), `est_promoteur`/`est_passif`/`est_detracteur` (A) → **NPS = (Σ prom. − Σ détr.) ÷ Σ réponses**.

### 1.6 Tickets service client — `fait_ticket` (instantané cumulatif)
1. Processus : demandes de support, de l'ouverture à la clôture.
2. **Grain : une ligne = un ticket.**
3. Dimensions : Date(ouverture), Date(clôture) — rôles multiples ; Client, Géographie, Canal, Catégorie (harmonisée), Priorité ; commande dégénérée (le produit n'existe pas au grain ticket : il se retrouve par la commande).
4. Faits : `est_clos` (A), `delai_resolution_h` (NA : médiane = KPI-05), `satisfaction` (composante NA), `est_satisfait` (A).

### 1.7 Satisfaction produit — `fait_satisfaction_produit_mois` (instantané périodique)
1. Processus : *dérivé* des faits ci-dessus, photographie mensuelle.
2. **Grain : une ligne = un produit × un mois.**
3. Dimensions : Date(mois), Produit.
4. Faits (A) : `unites_vendues`, `unites_retournees`, `nb_avis`, `nb_avis_negatifs` — les taux se recalculent à la lecture.

## 2. Matrice de bus (processus × dimensions conformes)

`●` = dimension conforme partagée · `○` = spécifique au processus · `—` = absent au grain.

| Processus / fait | Date | Produit | Client | Géo | Canal | Transporteur | Motif | Source avis | Thème | Catégorie ticket |
|---|---|---|---|---|---|---|---|---|---|---|
| Ventes | ● | ● | ● | ● | ● | — | — | — | — | — |
| Retours | ● (vente+retour) | ● | ● | ● | ● | — | ○ | — | — | — |
| Livraison | ● (3 rôles) | —* | ● | ● | ● | ○ | — | — | — | — |
| Avis | ● | ● | ● | ● | — | — | — | ○ | ○ (pont) | — |
| NPS | ● | —* | ● | ● | ● | — | — | — | ○ (pont) | — |
| Tickets | ● (2 rôles) | —* | ● | ● | ● | — | — | — | ○ (pont) | ○ |
| Satisfaction/mois | ● | ● | — | — | — | — | — | — | — | — | — |

\* Le produit se retrouve par le `id_commande` dégénéré (jointure avec `fait_vente`) —
c'est le mécanisme du drill-across Q7, pas une dimension au grain commande/ticket.

**Dimensions conformes** (une seule définition, mêmes clés partout) :
`dim_date`, `dim_produit`, `dim_client`, `dim_geo`, `dim_canal`.
**SCD2** (2 attributs seulement) : `dim_produit.code_fournisseur`,
`dim_client.segment_fidelite`. Tout le reste est SCD1.
Hiérarchies : Produit → sous-catégorie → catégorie · ville → région ·
sous-thème → thème · jour → semaine → mois → trimestre → année.
Chaque dimension contient un membre **« Inconnu » (`-1`)**.

## 3. Table de pont des thèmes — `fait_theme_verbatim`

Grain : **verbatim × thème × version du modèle** (`type_verbatim` ∈ avis/ticket/nps).
Un avis peut porter plusieurs thèmes : l'avis `AV124163` (« moteur arrêté…
attente au téléphone… ») produit 2 lignes de poids `0,5` (`QUAL_PANNE`,
`SAV_REPONSE`). Sans pondération, les avis négatifs 2025 passeraient de
1 847 à 2 220 comptages ; avec le facteur de pondération (`poids = 1/nb thèmes`,
Σ = 1 par verbatim), chaque agrégat par thème est exact.
`probabilite` (calibration du classifieur, lot 6) et `poids` sont distincts :
la probabilité dit *à quel point* le thème est présent, le poids *repartit* le verbatim.

## 4. Modèles conceptuel, logique, physique

**Conceptuel** — 3 magasins en constellation (`●` = fait, `○` = dimension conforme) :
- *Ventes et retours* : `fait_vente`, `fait_retour` ○ Date/Produit/Client/Géo/Canal (+ Motif)
- *Livraison* : `fait_livraison` ○ Date×3/Transporteur/Géo/Canal/Client
- *Satisfaction* : `fait_avis`, `fait_reponse_nps`, `fait_ticket`, `fait_satisfaction_produit_mois`, `fait_theme_verbatim` ○ Date/Produit/Client/Géo (+ Source, Catégorie, Thème)

**Logique** — tables et clés dans `dwh/ddl_or.sql` : clés de substitution
`bigint` calculées par l'ELT (stables, jamais séquencées), clés naturelles
conservées en attributs (`sku`, `id_client_nat`), types explicites
(`NUMERIC` pour les montants, `DATE` pour les rôles de date), grains en clés
primaires composées des faits.

**Physique** — schémas `argent` (staging dbt) / `or` (constellation) /
`semantique` (vues KPI du lot 5) ; index sur `(produit, date)`, `(motif, date)`,
`(transporteur, géo)`, `(date, thème)` ; contraintes `CHECK` sur les bornes
(note ∈ [1,5], probabilité ∈ [0,1], Σ… verrouillée par le poids ≤ 1).
Les vues matérialisées des agrégats fréquents sont posées au lot 4 (OLAP).

## 5. Règle SCD2 et requête de vérification (à exécuter après le lot 3)

Chaque fait est rattaché à la **version valide à sa date de fait**
(`date_vente` pour ventes/retours, `date_effet` annuelle pour le segment).
Clé stable : `hash(clé naturelle, valide_debut)` — le Blender Vitalis 600 a
deux lignes (`F03` jusqu'au 28/02/2025, `F07` dès le 01/03/2025) et leurs
clés ne changent pas d'une reconstruction à l'autre.

```sql
-- Taux de retour par version de fournisseur (attendu 2025 : F07 = 20,9 %)
SELECT p.code_fournisseur,
       SUM(r.quantite_retournee) * 1.0 / SUM(v.quantite) AS taux_retour
FROM "or".fait_vente v
LEFT JOIN "or".fait_retour r
  ON r.id_commande = v.id_commande AND r.num_ligne = v.num_ligne
JOIN "or".dim_produit p
  ON p.id_produit_dim = v.id_produit_dim   -- version déjà résolue à la date de vente
WHERE EXTRACT(YEAR FROM v.date_vente) = 2025
GROUP BY p.code_fournisseur;
-- Blender Vitalis 600 attendu : F03 4,7 % (311/6 557) puis F07 22,9 % (605/2 637)
```

## 6. Couverture des besoins (matrice Q1–Q14 du lot 1)

| Q | Fait(s) | Dimensions de lecture |
|---|---|---|
| Q1, Q3 | `fait_vente` + `fait_retour` (par `date_vente`) | Date, Produit, Motif |
| Q2 | idem, `dim_produit` versionnée (SCD2) | Fournisseur |
| Q4, Q5 | `fait_livraison` | Transporteur, Géo, Date(promise/livraison) |
| Q6 | `fait_reponse_nps` (composantes) | Géo, Canal, Client(segment SCD2) |
| Q7 | `fait_reponse_nps` ⋈ `fait_vente` via commande dégénérée | Produit (F07) |
| Q8 | `fait_avis` ⋈ `fait_theme_verbatim` (pondéré) | Thème, Produit, Date |
| Q9 | `fait_avis` | Produit, Source d'avis, Date |
| Q10, Q11 | `fait_ticket` (+ `fait_vente` pour Q11) | Catégorie, Canal, Priorité |
| Q12 | `fait_retour` ⋈ `fait_vente` | Produit, Motif, Date(vente) |
| Q13 | `fait_avis` ⋈ `fait_theme_verbatim` (4 sem. glissantes) | Produit, Thème=`QUAL_PANNE` |
| Q14 | catalogue des actions (réréfentiel, lot 3) + faits ci-dessus | Action × cause |

## 7. Acceptation du lot 2

- [x] Chaque fait a un **grain déclaré** (§1) ; **aucune mesure non additive stockée**
  (NPS, notes, délais : composantes uniquement).
- [x] Dimensions conformes + hiérarchies (§2), SCD2 limitée à 2 attributs avec
  clés stables (§5), table de pont pondérée (§3), schéma **constellation** justifié (§4).
- [x] Trois niveaux de modèle produits ; **DDL exécutable validée** sur PostgreSQL 16
  (19 tables, 40 FK, membres « Inconnu ») — `dwh/ddl_or.sql`.
- [x] Couverture : chaque question Q1–Q14 reliée à ses faits/dimensions (§6).
- [ ] Requête SCD2 §5 → valeurs attendues **après chargement du lot 3**
  (F07 20,9 % en 2025 ; Blender 600 : 4,7 % F03 / 22,9 % F07) — test dbt dédié au lot 3.

Prochaine étape : **lot 3** — ingestion bronze contrôlée, dbt argent→or,
tests de qualité, orchestration nocturne et publication atomique.
