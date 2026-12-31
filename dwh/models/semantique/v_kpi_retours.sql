-- Sémantique (KPI-01/08, cube Ventes et retours) : mailles mois de vente x produit x fournisseur x canal x région.
-- Le taux est un ratio de sommes ; il n'est jamais stocké ni pré-agrégé autrement.
with r_agg as (
    select id_commande, num_ligne,
           sum(quantite_retournee) as ret,
           sum(quantite_defaut) as def,
           sum(montant_rembourse) as rembourse
    from {{ ref('fait_retour') }} group by 1, 2
)
select
    date_trunc('month', v.date_vente)::date as mois,
    extract(year from v.date_vente)::int as annee,
    p.categorie, p.sku, p.libelle, p.code_fournisseur,
    c.canal, g.region,
    sum(v.quantite)::int as unites_vendues,
    coalesce(sum(r.ret), 0)::int as unites_retournees,
    coalesce(sum(r.def), 0)::int as unites_defaut,
    round(sum(v.montant_net))::bigint as montant_net_dh,
    coalesce(round(sum(r.rembourse)), 0)::bigint as montant_rembourse_dh,
    coalesce(sum(r.ret), 0) * 100.0 / nullif(sum(v.quantite), 0) as taux_retour_pct
from {{ ref('fait_vente') }} v
join {{ ref('dim_produit') }} p using (id_produit_dim)
join {{ ref('dim_canal') }} c using (id_canal)
join {{ ref('dim_geo') }} g using (id_geo)
left join r_agg r using (id_commande, num_ligne)
group by 1, 2, 3, 4, 5, 6, 7, 8
