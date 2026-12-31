-- Sémantique : avis par thème (pont pondéré) — négatifs et total, maille mois x catégorie x thème.
select
    date_trunc('month', a.date_avis)::date as mois,
    extract(year from a.date_avis)::int as annee,
    p.categorie,
    th.code_theme,
    th.theme,
    round(sum(ft.poids), 2) as avis_ponderes,
    round(sum(ft.poids) filter (where a.est_negatif = 1), 2) as avis_negatifs_ponderes
from {{ ref('fait_theme_verbatim') }} ft
join {{ ref('fait_avis') }} a on a.id_avis = ft.id_verbatim
join {{ ref('dim_theme') }} th using (id_theme)
join {{ ref('dim_produit') }} p on p.id_produit_dim = a.id_produit_dim
where ft.type_verbatim = 'avis'
group by 1, 2, 3, 4, 5
