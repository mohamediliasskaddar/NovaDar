-- Sémantique (KPI-03) : avis par mois x catégorie x source (notes déjà converties /5 en argent).
select
    date_trunc('month', a.date_avis)::date as mois,
    extract(year from a.date_avis)::int as annee,
    p.categorie,
    s.source,
    count(*)::int as nb_avis,
    avg(a.note_sur5) as note_moyenne,
    sum(a.est_negatif)::int as avis_negatifs,
    sum(a.est_negatif) * 100.0 / nullif(count(*), 0) as pct_negatifs
from {{ ref('fait_avis') }} a
join {{ ref('dim_produit') }} p using (id_produit_dim)
join {{ ref('dim_source_avis') }} s using (id_source)
group by 1, 2, 3, 4
