-- Or : canaux observés dans les flux (ventes, tickets, NPS via commandes).
with canaux as (
    select canal from {{ ref('stg_ventes') }}
    union select canal from {{ ref('stg_tickets') }}
)
select -1::smallint as id_canal, 'Inconnu'::text as canal
union all
select row_number() over (order by canal)::smallint, canal
from canaux where canal is not null and canal <> ''
