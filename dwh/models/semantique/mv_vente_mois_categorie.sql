{{ config(materialized='materialized_view') }}
-- Agrégat matérialisé (lot 4) : ventes/retours par mois x catégorie pour les tableaux de bord.
with r_agg as (
    select id_commande, num_ligne, sum(quantite_retournee) as ret
    from {{ ref('fait_retour') }} group by 1, 2
)
select
    date_trunc('month', v.date_vente)::date as mois,
    p.categorie,
    sum(v.quantite)::int as unites_vendues,
    coalesce(sum(r.ret), 0)::int as unites_retournees,
    coalesce(sum(r.ret), 0) * 100.0 / nullif(sum(v.quantite), 0) as taux_retour_pct
from {{ ref('fait_vente') }} v
join {{ ref('dim_produit') }} p using (id_produit_dim)
left join r_agg r using (id_commande, num_ligne)
group by 1, 2
