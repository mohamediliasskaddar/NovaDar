-- NovaDar — initialisation entrepôt (lot 0). Exécuté une fois par l'entrypoint
-- Postgres (POSTGRES_DB/POSTGRES_USER = novadar, propriétaire/pipeline).
-- Mots de passe des rôles lecteurs : valeurs de développement local par défaut,
-- à changer hors dépôt (.env / secrets) pour tout autre usage.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS raw        AUTHORIZATION novadar;
CREATE SCHEMA IF NOT EXISTS argent     AUTHORIZATION novadar;
CREATE SCHEMA IF NOT EXISTS "or"       AUTHORIZATION novadar;
CREATE SCHEMA IF NOT EXISTS semantique AUTHORIZATION novadar;
CREATE SCHEMA IF NOT EXISTS audit      AUTHORIZATION novadar;
CREATE SCHEMA IF NOT EXISTS rag        AUTHORIZATION novadar;

-- Rôles de consultation à moindre privilège : lecture seule, couche sémantique seule.
-- Aucun n'accède à raw/argent/or ; des rôles par région viendront au lot 5.
CREATE ROLE bi_lecteur        LOGIN PASSWORD 'bi';
CREATE ROLE assistant_lecteur LOGIN PASSWORD 'assistant';

REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA semantique TO bi_lecteur, assistant_lecteur;
-- Les GRANT SELECT sur les vues sémantiques sont posés par dbt (config grants).

CREATE TABLE IF NOT EXISTS audit.publication (
    id           SERIAL PRIMARY KEY,
    publie_le    TIMESTAMP NOT NULL DEFAULT now(),
    date_donnees DATE,
    id_execution TEXT,
    statut       TEXT,
    message      TEXT
);
