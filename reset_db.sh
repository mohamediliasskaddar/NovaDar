#!/usr/bin/env bash
# Réinitialise l'entrepôt NovaDar (schémas + bronze local). Usage : ./reset_db.sh
set -euo pipefail
docker exec -i novadar-postgres psql -q -U novadar -d novadar -v ON_ERROR_STOP=1 <<'SQL'
DROP SCHEMA IF EXISTS raw CASCADE;
DROP SCHEMA IF EXISTS argent CASCADE;
DROP SCHEMA IF EXISTS "or" CASCADE;
DROP SCHEMA IF EXISTS semantique CASCADE;
DROP SCHEMA IF EXISTS audit CASCADE;
DROP SCHEMA IF EXISTS rag CASCADE;
DROP SCHEMA IF EXISTS argent_build CASCADE;
DROP SCHEMA IF EXISTS "or_build" CASCADE;
DROP SCHEMA IF EXISTS semantique_build CASCADE;
DROP SCHEMA IF EXISTS argent_old CASCADE;
DROP SCHEMA IF EXISTS "or_old" CASCADE;
DROP SCHEMA IF EXISTS semantique_old CASCADE;
CREATE SCHEMA raw AUTHORIZATION novadar;
CREATE SCHEMA argent AUTHORIZATION novadar;
CREATE SCHEMA "or" AUTHORIZATION novadar;
CREATE SCHEMA semantique AUTHORIZATION novadar;
CREATE SCHEMA audit AUTHORIZATION novadar;
CREATE SCHEMA rag AUTHORIZATION novadar;
SQL
rm -rf data/bronze
echo "Entrepôt réinitialisé (schémas vides, bronze supprimé)."
