-- Argent (MDM) : rapprochement des fiches clients en double.
-- Clé : courriel en minuscules (téléphone normalisé en contrôle) ; fiche la plus ancienne conservée.
with ranked as (
    select *,
           row_number() over (
               partition by lower(trim(email))
               order by date_creation::date, id_client
           ) as rn
    from {{ source('raw', 'clients') }}
    where nullif(trim(email), '') is not null
)
select
    id_client as id_client_source,
    first_value(id_client) over (
        partition by lower(trim(email)) order by date_creation::date, id_client
    ) as id_client_nat,
    rn = 1 as est_fiche_conservee
from ranked
