# Lot 3 — Construction et alimentation de l'entrepôt (ELT)

Pipeline exécuté de bout en bout sur le jeu généré (PostgreSQL 16 local Docker) :
**101 fichiers historiques** puis **nuits quotidiennes du 01/01 au 28/02/2026**,
avec les 4 incidents de 2026 démontrés, publication atomique et rejeu idempotent.
Preuves dans `captures/` (`log_historique`, `log_nuits`, `log_nuits_suite`,
`log_forcer`, `log_publication`, `log_verification_scd2`, `idem_avant/apres`).

## 1. Chaîne implémentée

```
sources (CSV FR/EN, JSONL) ─► ingestion/extraire.py ─► data/bronze/<flux>/*.parquet (datés, rejouables)
                                                  └─► raw.* (texte) + audit (journal SHA-256, contrôles, alertes, forçages)
raw ─► dbt argent (stg_*, nettoyage, dédup, masquage, MDM, anomalies)
     ─► dbt or (dim_date/produit SCD2/client SCD2/geo/canal/… + 7 faits de la constellation du lot 2)
     ─► dbt semantique (v_taux_retour, v_nps, v_note_avis, v_publication)
construction en schémas *_build ─► dbt test ─► bascule atomique (une transaction) ou refus tracé
```

- **Ingestion incrémentale par fichier** : chaque fichier source n'est chargé
  qu'une fois (empreinte SHA-256 dans `audit.fichiers_charges`) ; le repère
  `audit.etl_controle` n'avance qu'après succès. Relancer une nuit déjà chargée
  = 271 fichiers ignorés, **0 rechargé** (preuve idempotence ci-dessous).
- **Contrôles bloquants** : fichier vide ; volume quotidien < 50 % de la moyenne
  des 30 derniers chargements réussis.
- **Forçage humain tracé** : `extraire.py forcer <flux> <date> "<motif>"` inscrit
  dans `audit.forcages` (+ alerte) ; seuls les fichiers ≥ cette date sont débloqués.
- **Publication atomique** : `orchestrer.py` construit dans `argent_build/or_build/
  semantique_build`, ne bascule (renommage des schémas en une transaction) que si
  `dbt test` passe ; un échec laisse la version publiée intacte et journalise
  `audit.publication` (statut `refusee`) + alerte critique.
  Le DAG Airflow `airflow/dags/pipeline_nocturne.py` rejoue exactement cette chaîne
  (mêmes fonctions) ; en local, `orchestrer.py` est l'équivalent exécuté au lot 3.
- **Reconstruction dbt complète à chaque publication** (16 s) plutôt qu'incrémentale
  par modèle : l'incrémentalité porte à l'ingestion ; la reconstruction en schémas
  `_build` garantit qu'aucune nuit ne publie un état partiel. Les tables `or`
  reconstruites portent les mêmes clés stables d'une exécution à l'autre.

## 2. Transformations argent → or (les défauts sont traités par le pipeline)

| Défaut source | Traitement (dbt argent) |
|---|---|
| CSV français 2022-2023 (`;`, virgule décimale) | détection du séparateur à l'ingestion ; `num()` en argent |
| Anciens codes article (avant 01/01/2024) | jointure `ref_correspondance_codes_articles` |
| Motifs codés de 4 façons (16 libellés) | `CASE` → 5 codes `DEF/NCD/ABI/RET/ERR`, inconnu → `INC` (anomalies) |
| Événements de livraison en double (4 371) | dédup `(commande, événement, horodatage tronqué)` ; fuseaux ignorés par troncature à la seconde |
| Avis en double (342) | dédup `(commande, produit, texte)` |
| Notes sur 10 (EchoAvis dès 02/02/2026) | `note × 5 / echelle` + contrôle [1,5] |
| Téléphones/courriels dans les textes (~3 % des avis) | masquage regex `[TÉLÉPHONE]`/`[COURRIEL]` en argent, **avant** tout usage aval (test dbt dédié) |
| 700 clients en double | MDM (`int_client_mdm`) : courriel minuscules, fiche la plus ancienne ; segments rattachés au client canonique |
| Catégories tickets (16 variantes) | harmonisation → 6 codes (constaté au profilage : `Produit défectueux`/`Panne produit`/`PRD` → `PRODUIT_DEFECTUEUX`, etc.) |
| Nouvel outil tickets 02/02/2026 | alias de colonnes à l'ingestion (`ticket_id→id_ticket`, `code_motif→categorie`, `csat→satisfaction`), 2 formats de date en argent |
| SCD2 (fournisseur, segment) | versions calculées en or ; chaque fait rattaché à la version valide à sa date (clé stable `md5(naturel\|début)`) |

Lignes rejetées → `argent.anomalies` (règles : SKU inconnu, motif `INC`, note hors
bornes, satisfaction hors bornes, événement inconnu). Sur ce jeu, après
harmonisation, **0 ligne rejetée** : les défauts sont dédoublonnés/traduits
plutôt que rejetés — les incidents bloquants, eux, sont au niveau fichier (§3).

## 3. Les 4 incidents 2026, démontrés

| Incident | Comportement observé (captures) |
|---|---|
| Tickets vide du 14/01/2026 | **Bloqué**, alerte critique, rien publié pour ce flux ; les autres flux continuent, la nuit du 15/01 reprend les tickets (14/01 reste manquant et tracé — contrôle de complétude au lot 5) |
| Ventes du 15/01/2026 livrées deux fois | `ventes_20260115 (1).csv` chargée (227 lignes), `ventes_20260115.csv` **ignorée** (SHA-256) → 0 doublon, `fait_vente` = 308 555 lignes |
| Chute tickets dès le 02/02/2026 | **Bloquée** : 7 lignes vs moyenne 18,3 (30 dernières nuits) ; puis **chargée après validation** : `forcer tickets 2026-02-02 "nouvel outil de support annoncé au compte rendu du 21/01/2026 — validé par le Data Steward"`, motif tracé dans le journal et les alertes |
| Notes sur 10 (EchoAvis) | converties en argent (`note × 5 / echelle`), contrôle [1,5] vert |

## 4. Tests (26/26 verts à la publication)

Tests génériques dbt (unicité/non-nullité des clés, grain des faits) +
tests singuliers : **repères 2024/2025** (102 195 unités et 66 140 commandes
en 2025 ; taux 5,2 %/6,8 % ; NPS 39,9/36,6), **SCD2 Blender Vitalis 600**
(F03 : 311 retours / 6 557 vendus = 4,7 % ; F07 : 605 / 2 637 = 22,9 %),
**aucun téléphone/courriel** dans les textes argent masqués,
**pondération du pont** (Σ poids = 1 par verbatim), bornes notes/scores.
Les échecs intermédiaires du premier run (colonne ambiguë, tables d'audit
absentes après reset, alias appliqué au mauvais flux, fenêtre de test SCD2
incomplète avant les nuits 2026) ont été corrigés dans le code — la publication
refusée intermédiaire est elle-même la démonstration que rien n'est publié
quand un test échoue.

## 5. Idempotence prouvée

Rejeu intégral des nuits 15/01→28/02 + republication complète :
**271 fichiers ignorés, 0 rechargé**, totaux publiés inchangés
(`captures/idem_avant.txt` ≡ `idem_apres.txt` : ventes 308 555 lignes /
365 228 unités, retours 18 225, avis 34 108, tickets 20 025).

## 6. Volumes publiés (couche or)

| Table | Lignes | Repère |
|---|---|---|
| `fait_vente` | 308 555 | 102 195 unités / 66 140 commandes en 2025 ✔ |
| `fait_retour` | 18 225 | taux 2025 : 6 915 retournées = 6,8 % ✔ |
| `fait_avis` | 34 108 | 34 501 bruts − 342 doublons − sans-texte gérés ✔ |
| `fait_ticket` | 20 025 | hors fichier vide du 14/01 ✔ |
| `fait_theme_verbatim` | 3 378 | thèmes annotés qualité (lot 3) ; classifieur au lot 6 |

## 7. Reproduction

```bash
docker compose up -d
./reset_db.sh
.venv/bin/python ingestion/extraire.py historique
.venv/bin/python orchestrer.py --sans-ingestion          # 1re publication (fin 2025, tests repères en attente des nuits 2026 -> publication refusée tant que les retours de jan-fév 2026 ne sont pas chargés)
.venv/bin/python ingestion/extraire.py nuits 2026-01-01 2026-02-28   # exit 1 : tickets 14/01 bloqué (attendu)
.venv/bin/python ingestion/extraire.py nuits 2026-01-15 2026-02-28   # exit 1 : tickets 02/02 bloqué (attendu)
.venv/bin/python ingestion/extraire.py forcer tickets 2026-02-02 "nouvel outil, CR 21/01/2026"
.venv/bin/python ingestion/extraire.py nuits 2026-02-02 2026-02-28
.venv/bin/python orchestrer.py --sans-ingestion          # publication atomique, 26/26 tests
```

Prochaine étape : **lot 4** — cubes et diagnostic OLAP en six opérations
(+ drill-across), catalogue d'au moins 10 analyses SQL.
