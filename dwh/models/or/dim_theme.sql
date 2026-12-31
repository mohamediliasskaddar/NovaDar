-- Or : thèmes des verbatims (hiérarchie thème -> sous-thème lue dans le libellé du référentiel).
select -1::smallint as id_theme, 'INCONNU'::text as code_theme, 'Inconnu'::text as theme, null::text as sous_theme
union all
select row_number() over (order by code_theme)::smallint,
       code_theme,
       split_part(libelle, ' — ', 1) as theme,
       split_part(libelle, ' — ', 2) as sous_theme
from {{ source('raw', 'ref_themes') }}
