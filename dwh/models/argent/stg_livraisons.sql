-- Argent : événements transporteur dédoublonnés (commande, événement, horodatage tronqué à la seconde).
with dedup as (
    select *,
           row_number() over (
               partition by id_commande, evenement, substr(horodatage, 1, 19)
               order by _charge_le
           ) as rn
    from {{ source('raw', 'livraisons') }}
)
select
    id_commande,
    transporteur,
    evenement,
    substr(horodatage, 1, 19)::timestamp as ts_evenement,
    date_promise::date as date_promise,
    etat_colis,
    _fichier
from dedup
where rn = 1
