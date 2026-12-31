-- Or : pont verbatim x thème (pondéré). Lot 3 : thèmes de l'annotation qualité (version annotated_quality_v1) ;
-- le classifieur du lot 6 écrira la même table avec sa version de modèle.
select
    'avis'::text as type_verbatim,
    a.id_avis as id_verbatim,
    coalesce(th.id_theme, -1) as id_theme,
    f.date_avis as date_verbatim,
    f.id_produit_dim,
    'annotated_quality_v1'::text as version_modele,
    1.0::numeric(5,4) as probabilite,
    (1.0 / a.nb_themes)::numeric(6,4) as poids
from {{ ref('stg_avis_annotes') }} a
join {{ ref('fait_avis') }} f using (id_avis)
cross join unnest(a.themes_liste) as t(code_theme)
left join {{ ref('dim_theme') }} th on th.code_theme = t.code_theme
