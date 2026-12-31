-- Or : catégories de tickets harmonisées (argent) -> dimension.
select -1::smallint as id_categorie_ticket, 'INCONNUE'::text as code, 'Inconnu'::text as libelle
union all
select row_number() over (order by categorie_code)::smallint, categorie_code, categorie_code
from (select distinct categorie_code from {{ ref('stg_tickets') }}) t
