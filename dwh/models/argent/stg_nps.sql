-- Argent : réponses NPS (verbatim masqué).
select
    id_reponse,
    date_reponse::date as date_reponse,
    id_commande,
    id_client,
    score::int as score,
    {{ masque("verbatim") }} as verbatim_masque,
    _fichier
from {{ source('raw', 'nps') }}
