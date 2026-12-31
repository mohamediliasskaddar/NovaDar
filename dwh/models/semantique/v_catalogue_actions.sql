-- Sémantique : catalogue des actions correctives (référentiel du lot 1, source de chiffrer_action).
select
    code_action,
    action,
    cout_unitaire_dh::numeric as cout_unitaire_dh,
    unite,
    capacite::int as capacite,
    effet_estime
from {{ source('raw', 'ref_catalogue_actions') }}
