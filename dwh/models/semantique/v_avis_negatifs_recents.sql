-- Sémantique (opérationnel) : avis négatifs récents à traiter, texte déjà masqué en argent.
select
    a.id_avis,
    a.date_avis,
    p.sku,
    p.libelle,
    a.note_sur5,
    g.region,
    s.texte_masque
from {{ ref('fait_avis') }} a
join {{ ref('dim_produit') }} p using (id_produit_dim)
join {{ ref('dim_geo') }} g using (id_geo)
join {{ ref('stg_avis') }} s using (id_avis)
where a.est_negatif = 1
order by a.date_avis desc
