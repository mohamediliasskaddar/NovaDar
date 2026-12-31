-- Argent : segments de fidélité annuels, rattachés au client canonique (MDM).
select
    coalesce(m.id_client_nat, s.id_client) as id_client_nat,
    s.date_effet::date as date_effet,
    s.segment,
    extract(year from s.date_effet::date)::int as annee_effet
from {{ source('raw', 'segments_fidelite') }} s
left join {{ ref('int_client_mdm') }} m on m.id_client_source = s.id_client
