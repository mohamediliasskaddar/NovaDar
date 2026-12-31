-- Or : fait_avis, grain = avis. Texte masqué uniquement en argent ; ici composantes.
select
    a.id_avis,
    a.date_avis,
    coalesce(p.id_produit_dim, -1) as id_produit_dim,
    coalesce(cl.id_client_dim, -1) as id_client_dim,
    coalesce(v.id_geo, -1) as id_geo,
    coalesce(s.id_source, -1) as id_source,
    a.id_commande,
    a.note_sur5,
    (a.note_sur5 <= 2)::int as est_negatif,
    a.a_texte
from {{ ref('stg_avis') }} a
left join {{ ref('dim_produit') }} p
  on p.sku = a.sku and a.date_avis between p.valide_debut and coalesce(p.valide_fin, DATE '9999-12-31')
left join {{ ref('int_client_mdm') }} m on m.id_client_source = a.id_client
left join {{ ref('dim_client') }} cl
  on cl.id_client_nat = coalesce(m.id_client_nat, a.id_client)
 and a.date_avis between cl.valide_debut and coalesce(cl.valide_fin, DATE '9999-12-31')
left join (select distinct on (id_commande) id_commande, id_geo from {{ ref('fait_vente') }} order by id_commande, num_ligne) v
  using (id_commande)
left join {{ ref('dim_source_avis') }} s on s.source = a.source
