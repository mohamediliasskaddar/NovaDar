-- NovaDar — Lot 2 : modèle physique de la couche OR (constellation).
-- Conception validée par exécution sur PostgreSQL 16 (base de test du lot 2) ;
-- en production (lot 3), ces tables sont créées/gérées par dbt sur la base du
-- même modèle logique. Clés de substitution SCD2 STABLES : calculées par l'ELT
-- (empreinte de la clé naturelle + date de début de version), jamais séquencées.
-- Règle : aucun ratio ni score non additif stocké — uniquement leurs composantes.

CREATE SCHEMA IF NOT EXISTS "or";

DROP TABLE IF EXISTS "or".fait_theme_verbatim CASCADE;
DROP TABLE IF EXISTS "or".fait_satisfaction_produit_mois CASCADE;
DROP TABLE IF EXISTS "or".fait_ticket CASCADE;
DROP TABLE IF EXISTS "or".fait_reponse_nps CASCADE;
DROP TABLE IF EXISTS "or".fait_avis CASCADE;
DROP TABLE IF EXISTS "or".fait_livraison CASCADE;
DROP TABLE IF EXISTS "or".fait_retour CASCADE;
DROP TABLE IF EXISTS "or".fait_vente CASCADE;
DROP TABLE IF EXISTS "or".dim_priorite CASCADE;
DROP TABLE IF EXISTS "or".dim_categorie_ticket CASCADE;
DROP TABLE IF EXISTS "or".dim_source_avis CASCADE;
DROP TABLE IF EXISTS "or".dim_theme CASCADE;
DROP TABLE IF EXISTS "or".dim_motif_retour CASCADE;
DROP TABLE IF EXISTS "or".dim_transporteur CASCADE;
DROP TABLE IF EXISTS "or".dim_produit CASCADE;
DROP TABLE IF EXISTS "or".dim_client CASCADE;
DROP TABLE IF EXISTS "or".dim_canal CASCADE;
DROP TABLE IF EXISTS "or".dim_geo CASCADE;
DROP TABLE IF EXISTS "or".dim_date CASCADE;

CREATE TABLE "or".dim_date (
    date        DATE PRIMARY KEY,
    jour        INT NOT NULL,
    semaine_iso INT NOT NULL,
    mois        INT NOT NULL,
    trimestre   INT NOT NULL,
    annee       INT NOT NULL,
    est_weekend BOOLEAN NOT NULL,
    CHECK (mois BETWEEN 1 AND 12 AND trimestre BETWEEN 1 AND 4)
);

CREATE TABLE "or".dim_geo (          -- SCD1 ; hiérarchie ville -> région
    id_geo      SMALLINT PRIMARY KEY,
    ville       TEXT NOT NULL UNIQUE,
    region      TEXT NOT NULL,
    est_magasin BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE "or".dim_canal (        -- SCD1
    id_canal SMALLINT PRIMARY KEY,
    canal    TEXT NOT NULL UNIQUE    -- web | appli | magasin
);

CREATE TABLE "or".dim_client (       -- SCD2 sur segment_fidelite ; données pseudonymisées (ni nom, ni courriel, ni téléphone)
    id_client_dim        BIGINT PRIMARY KEY,
    id_client_nat        TEXT NOT NULL,             -- clé MDM résolue (lot 1)
    ville                TEXT,
    region               TEXT,
    segment_fidelite     TEXT NOT NULL,             -- Standard | Argent | Or  (SCD2, recalcul au 1er janv.)
    date_creation        DATE,
    consentement_marketing BOOLEAN,
    valide_debut         DATE NOT NULL,
    valide_fin           DATE,
    est_courant          BOOLEAN NOT NULL,
    UNIQUE (id_client_nat, valide_debut),
    CHECK (valide_fin IS NULL OR valide_fin >= valide_debut)
);

CREATE TABLE "or".dim_produit (      -- SCD2 sur code_fournisseur uniquement
    id_produit_dim  BIGINT PRIMARY KEY,
    sku             TEXT NOT NULL,
    ancien_code     TEXT,
    libelle         TEXT,
    marque          TEXT,
    sous_categorie  TEXT,
    categorie       TEXT NOT NULL,                  -- produit -> sous-catégorie -> catégorie
    code_fournisseur TEXT NOT NULL,                 -- SCD2 : F03 -> F07 (Vitalis, 01/03/2025)
    prix_catalogue  NUMERIC(10,2),
    valide_debut    DATE NOT NULL,
    valide_fin      DATE,
    est_courant     BOOLEAN NOT NULL,
    UNIQUE (sku, valide_debut),
    CHECK (valide_fin IS NULL OR valide_fin >= valide_debut)
);

CREATE TABLE "or".dim_transporteur ( -- SCD1
    id_transporteur SMALLINT PRIMARY KEY,
    nom             TEXT NOT NULL UNIQUE,           -- RapidColis | AtlasExpress | SahelLog
    zones           TEXT,
    delai_contractuel_j INT
);

CREATE TABLE "or".dim_motif_retour ( -- SCD1 : 5 codes harmonisés (lot 1)
    id_motif SMALLINT PRIMARY KEY,
    code     TEXT NOT NULL UNIQUE,                  -- DEF | NCD | ABI | RET | ERR
    libelle  TEXT NOT NULL
);

CREATE TABLE "or".dim_theme (        -- SCD1 ; hiérarchie sous-thème -> thème
    id_theme   SMALLINT PRIMARY KEY,
    code_theme TEXT NOT NULL UNIQUE,                -- ex. QUAL_PANNE
    theme      TEXT NOT NULL,
    sous_theme TEXT
);

CREATE TABLE "or".dim_source_avis (  -- SCD1
    id_source SMALLINT PRIMARY KEY,
    source    TEXT NOT NULL UNIQUE                  -- site | EchoAvis
);

CREATE TABLE "or".dim_categorie_ticket ( -- SCD1 (catégories harmonisées, lot 3)
    id_categorie_ticket SMALLINT PRIMARY KEY,
    code     TEXT NOT NULL UNIQUE,
    libelle  TEXT
);

CREATE TABLE "or".dim_priorite (
    id_priorite SMALLINT PRIMARY KEY,
    priorite    TEXT NOT NULL UNIQUE
);

-- Faits transactionnels -------------------------------------------------------
CREATE TABLE "or".fait_vente (
    id_commande     TEXT NOT NULL,                  -- dimension dégénérée
    num_ligne       INT  NOT NULL,
    date_vente      DATE NOT NULL REFERENCES "or".dim_date(date),
    id_produit_dim  BIGINT NOT NULL REFERENCES "or".dim_produit(id_produit_dim),  -- version valide à date_vente
    id_client_dim   BIGINT NOT NULL REFERENCES "or".dim_client(id_client_dim),    -- version valide à date_vente
    id_geo          SMALLINT NOT NULL REFERENCES "or".dim_geo(id_geo),
    id_canal        SMALLINT NOT NULL REFERENCES "or".dim_canal(id_canal),
    quantite        INT NOT NULL,                   -- additif
    prix_unitaire   NUMERIC(10,2) NOT NULL,         -- attribut de mesure (non sommé tel quel)
    remise_pct      NUMERIC(5,2) NOT NULL DEFAULT 0,
    montant_net     NUMERIC(12,2) NOT NULL,         -- quantite * prix * (1 - remise/100) : additif (DH)
    PRIMARY KEY (id_commande, num_ligne)
);

CREATE TABLE "or".fait_retour (
    id_retour           TEXT PRIMARY KEY,
    id_commande         TEXT NOT NULL,              -- dimension dégénérée (lien vers la vente d'origine)
    num_ligne           INT  NOT NULL,
    date_retour         DATE NOT NULL REFERENCES "or".dim_date(date),
    date_vente          DATE NOT NULL REFERENCES "or".dim_date(date),   -- rôle : rattachement du taux (lot 1)
    id_produit_dim      BIGINT NOT NULL REFERENCES "or".dim_produit(id_produit_dim), -- version valide à date_vente
    id_client_dim       BIGINT NOT NULL REFERENCES "or".dim_client(id_client_dim),
    id_geo              SMALLINT NOT NULL REFERENCES "or".dim_geo(id_geo),
    id_canal            SMALLINT NOT NULL REFERENCES "or".dim_canal(id_canal),
    id_motif            SMALLINT NOT NULL REFERENCES "or".dim_motif_retour(id_motif),
    quantite_retournee  INT NOT NULL,               -- additif
    quantite_defaut     INT NOT NULL DEFAULT 0,     -- additif (= quantite_retournee si motif DEF, sinon 0)
    montant_rembourse   NUMERIC(12,2) NOT NULL,     -- additif (DH)
    CHECK (quantite_defaut BETWEEN 0 AND quantite_retournee)
);

CREATE TABLE "or".fait_avis (
    id_avis        TEXT PRIMARY KEY,
    date_avis      DATE NOT NULL REFERENCES "or".dim_date(date),
    id_produit_dim BIGINT NOT NULL REFERENCES "or".dim_produit(id_produit_dim),
    id_client_dim  BIGINT NOT NULL REFERENCES "or".dim_client(id_client_dim),
    id_geo         SMALLINT REFERENCES "or".dim_geo(id_geo),        -- via commande/client ; NULL -> -1 en ELT si inconnu
    id_source      SMALLINT NOT NULL REFERENCES "or".dim_source_avis(id_source),
    id_commande    TEXT,                                            -- dimension dégénérée
    note_sur5      NUMERIC(3,2) NOT NULL,                           -- composante : sommée puis divisée par le comptage
    est_negatif    SMALLINT NOT NULL CHECK (est_negatif IN (0,1)),  -- additif (note <= 2)
    a_texte        SMALLINT NOT NULL CHECK (a_texte IN (0,1)),      -- additif (avis exploitables texte)
    CHECK (note_sur5 BETWEEN 1 AND 5)
);

CREATE TABLE "or".fait_reponse_nps (
    id_reponse     TEXT PRIMARY KEY,
    date_reponse   DATE NOT NULL REFERENCES "or".dim_date(date),
    id_client_dim  BIGINT NOT NULL REFERENCES "or".dim_client(id_client_dim),
    id_geo         SMALLINT REFERENCES "or".dim_geo(id_geo),
    id_canal       SMALLINT REFERENCES "or".dim_canal(id_canal),
    id_commande    TEXT,                                            -- dimension dégénérée
    score          SMALLINT NOT NULL CHECK (score BETWEEN 0 AND 10), -- stocké pour drill-through, jamais moyenné
    est_promoteur  SMALLINT NOT NULL CHECK (est_promoteur IN (0,1)), -- additif
    est_passif     SMALLINT NOT NULL CHECK (est_passif IN (0,1)),    -- additif
    est_detracteur SMALLINT NOT NULL CHECK (est_detracteur IN (0,1)) -- additif ; NPS = (prom-détr.)/réponses
);

-- Faits instantanés cumulatifs (rôles multiples de dim_date) ------------------
CREATE TABLE "or".fait_livraison (
    id_commande    TEXT PRIMARY KEY,                                -- grain : 1 commande
    date_expedition DATE REFERENCES "or".dim_date(date),
    date_promise    DATE NOT NULL REFERENCES "or".dim_date(date),
    date_livraison  DATE REFERENCES "or".dim_date(date),            -- NULL si pas encore livrée
    id_transporteur SMALLINT NOT NULL REFERENCES "or".dim_transporteur(id_transporteur),
    id_geo          SMALLINT NOT NULL REFERENCES "or".dim_geo(id_geo),
    id_canal        SMALLINT NOT NULL REFERENCES "or".dim_canal(id_canal),
    id_client_dim   BIGINT NOT NULL REFERENCES "or".dim_client(id_client_dim),
    est_livree      SMALLINT NOT NULL CHECK (est_livree IN (0,1)),      -- additif
    est_a_temps     SMALLINT NOT NULL CHECK (est_a_temps IN (0,1)),      -- additif (livrée <= promise)
    est_endommage   SMALLINT NOT NULL CHECK (est_endommage IN (0,1)),    -- additif
    delai_livraison_jours INT                                           -- non additif : moyenne/médiane dérivées
);

CREATE TABLE "or".fait_ticket (
    id_ticket     TEXT PRIMARY KEY,
    date_ouverture DATE NOT NULL REFERENCES "or".dim_date(date),
    date_cloture   DATE REFERENCES "or".dim_date(date),             -- NULL si encore ouvert
    id_client_dim  BIGINT NOT NULL REFERENCES "or".dim_client(id_client_dim),
    id_geo         SMALLINT REFERENCES "or".dim_geo(id_geo),
    id_canal       SMALLINT NOT NULL REFERENCES "or".dim_canal(id_canal),
    id_categorie_ticket SMALLINT NOT NULL REFERENCES "or".dim_categorie_ticket(id_categorie_ticket),
    id_priorite    SMALLINT NOT NULL REFERENCES "or".dim_priorite(id_priorite),
    id_commande    TEXT,                                            -- dimension dégénérée (lien drill-across)
    est_clos       SMALLINT NOT NULL CHECK (est_clos IN (0,1)),
    delai_resolution_h NUMERIC(8,2),                                -- non additif : médiane dérivée (KPI-05)
    satisfaction   SMALLINT CHECK (satisfaction BETWEEN 1 AND 5),   -- non additif : composante ci-dessous
    est_satisfait  SMALLINT NOT NULL CHECK (est_satisfait IN (0,1)) -- additif (satisfaction >= 4)
);

-- Fait instantané périodique --------------------------------------------------
CREATE TABLE "or".fait_satisfaction_produit_mois (
    id_produit_dim BIGINT NOT NULL REFERENCES "or".dim_produit(id_produit_dim),
    date_mois      DATE NOT NULL REFERENCES "or".dim_date(date),    -- 1er jour du mois
    unites_vendues    INT NOT NULL,                                 -- additif
    unites_retournees INT NOT NULL,                                 -- additif (rattachées à la vente du mois)
    nb_avis           INT NOT NULL,                                 -- additif
    nb_avis_negatifs  INT NOT NULL,                                 -- additif (note <= 2)
    PRIMARY KEY (id_produit_dim, date_mois)
);

-- Table de pont / fait de thèmes (grain : verbatim x thème x version du modèle)
CREATE TABLE "or".fait_theme_verbatim (
    type_verbatim  TEXT NOT NULL CHECK (type_verbatim IN ('avis','ticket','nps')),
    id_verbatim    TEXT NOT NULL,
    id_theme       SMALLINT NOT NULL REFERENCES "or".dim_theme(id_theme),
    date_verbatim  DATE REFERENCES "or".dim_date(date),
    id_produit_dim BIGINT REFERENCES "or".dim_produit(id_produit_dim),
    version_modele TEXT NOT NULL,
    probabilite    NUMERIC(5,4) NOT NULL CHECK (probabilite BETWEEN 0 AND 1),
    poids          NUMERIC(6,4) NOT NULL CHECK (poids > 0 AND poids <= 1),  -- 1/nb_thèmes du verbatim : Σ poids = 1
    PRIMARY KEY (type_verbatim, id_verbatim, id_theme, version_modele)
);

CREATE INDEX fait_vente_produit_idx     ON "or".fait_vente(id_produit_dim, date_vente);
CREATE INDEX fait_retour_vente_idx      ON "or".fait_retour(id_produit_dim, date_vente);
CREATE INDEX fait_retour_motif_idx      ON "or".fait_retour(id_motif, date_vente);
CREATE INDEX fait_avis_theme_date_idx   ON "or".fait_theme_verbatim(date_verbatim, id_theme);
CREATE INDEX fait_avis_produit_idx      ON "or".fait_avis(id_produit_dim, date_avis);
CREATE INDEX fait_livraison_transp_idx  ON "or".fait_livraison(id_transporteur, id_geo);

-- Membres « Inconnu » (-1) des petites dimensions + dimensions SCD2
INSERT INTO "or".dim_geo VALUES (-1, 'Inconnu', 'Inconnu', FALSE);
INSERT INTO "or".dim_canal VALUES (-1, 'Inconnu');
INSERT INTO "or".dim_transporteur VALUES (-1, 'Inconnu', NULL, NULL);
INSERT INTO "or".dim_motif_retour VALUES (-1, 'INC', 'Inconnu');
INSERT INTO "or".dim_theme VALUES (-1, 'INCONNU', 'Inconnu', NULL);
INSERT INTO "or".dim_source_avis VALUES (-1, 'inconnu');
INSERT INTO "or".dim_categorie_ticket VALUES (-1, 'INCONNUE', 'Inconnu');
INSERT INTO "or".dim_priorite VALUES (-1, 'inconnue');
INSERT INTO "or".dim_client VALUES (-1, 'INCONNU', NULL, NULL, 'Inconnu', NULL, NULL, DATE '1900-01-01', NULL, TRUE);
INSERT INTO "or".dim_produit VALUES (-1, 'INCONNU', NULL, 'Inconnu', NULL, NULL, 'Inconnu', 'INCONNU', NULL, DATE '1900-01-01', NULL, TRUE);
