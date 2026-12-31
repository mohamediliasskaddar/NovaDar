select -1::smallint as id_priorite, 'inconnue'::text as priorite
union all
select row_number() over (order by priorite)::smallint, priorite
from (select distinct priorite from {{ ref('stg_tickets') }} where priorite is not null) t
