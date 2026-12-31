-- Or : fait_vente, grain = ligne de commande. Produit/client : version valide à la date de vente.
select
    v.id_commande,
    v.num_ligne,
    v.date_vente,
    coalesce(p.id_produit_dim, -1) as id_produit_dim,
    coalesce(cl.id_client_dim, -1) as id_client_dim,
    coalesce(g.id_geo, -1) as id_geo,
    coalesce(ca.id_canal, -1) as id_canal,
    v.quantite,
    v.prix_unitaire,
    v.remise_pct,
    (v.quantite * v.prix_unitaire * (1 - coalesce(v.remise_pct, 0) / 100))::numeric(12,2) as montant_net
from {{ ref('stg_ventes') }} v
left join {{ ref('dim_produit') }} p
  on p.sku = v.sku and v.date_vente between p.valide_debut and coalesce(p.valide_fin, DATE '9999-12-31')
left join {{ ref('int_client_mdm') }} m on m.id_client_source = v.id_client
left join {{ ref('dim_client') }} cl
  on cl.id_client_nat = coalesce(m.id_client_nat, v.id_client)
 and v.date_vente between cl.valide_debut and coalesce(cl.valide_fin, DATE '9999-12-31')
left join {{ ref('dim_geo') }} g on g.ville = v.ville_livraison
left join {{ ref('dim_canal') }} ca on ca.canal = v.canal
