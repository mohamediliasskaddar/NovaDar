select -1::smallint as id_motif, 'INC'::text as code, 'Inconnu'::text as libelle
union all
select row_number() over (order by code_motif)::smallint, code_motif, libelle
from {{ source('raw', 'ref_motifs_retour') }}
