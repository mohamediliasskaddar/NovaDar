select -1::smallint as id_transporteur, 'Inconnu'::text as nom, null::text as zones, null::int as delai_contractuel_j
union all
select row_number() over (order by transporteur)::smallint,
       transporteur, zones,
       (regexp_match(delai_contractuel_j, '^\s*(\d+)'))[1]::int
from {{ source('raw', 'ref_transporteurs') }}
