-- Sémantique : note moyenne des avis par année et catégorie (notes converties /5 en argent).
select
    extract(year from a.date_avis)::int as annee,
    p.categorie,
    count(*)::int as nb_avis,
    avg(a.note_sur5) as note_moyenne,
    sum(a.est_negatif)::int as avis_negatifs
from {{ ref('fait_avis') }} a
join {{ ref('dim_produit') }} p using (id_produit_dim)
group by 1, 2
