-- Or : géographie (ville -> région), + membre Inconnu.
select -1::smallint as id_geo, 'Inconnu'::text as ville, 'Inconnu'::text as region, false as est_magasin
union all
select row_number() over (order by ville)::smallint, ville, region, (magasin = 'oui')
from {{ source('raw', 'ref_villes') }}
