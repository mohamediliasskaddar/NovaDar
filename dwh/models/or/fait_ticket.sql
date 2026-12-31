-- Or : fait_ticket, grain = ticket (instantané cumulatif ouverture/clôture).
select
    t.id_ticket,
    t.ouvert_le::date as date_ouverture,
    t.cloture_le::date as date_cloture,
    coalesce(cl.id_client_dim, -1) as id_client_dim,
    coalesce(g.id_geo, -1) as id_geo,
    coalesce(ca.id_canal, -1) as id_canal,
    coalesce(ct.id_categorie_ticket, -1) as id_categorie_ticket,
    coalesce(pr.id_priorite, -1) as id_priorite,
    t.id_commande,
    (t.cloture_le is not null)::int as est_clos,
    (extract(epoch from (t.cloture_le - t.ouvert_le)) / 3600)::numeric(8,2) as delai_resolution_h,
    t.satisfaction,
    (t.satisfaction >= 4)::int as est_satisfait
from {{ ref('stg_tickets') }} t
left join {{ ref('int_client_mdm') }} m on m.id_client_source = t.id_client
left join {{ ref('dim_client') }} cl
  on cl.id_client_nat = coalesce(m.id_client_nat, t.id_client)
 and t.ouvert_le::date between cl.valide_debut and coalesce(cl.valide_fin, DATE '9999-12-31')
left join {{ ref('stg_clients') }} sc
  on sc.id_client_nat = coalesce(m.id_client_nat, t.id_client)
left join {{ ref('dim_geo') }} g on g.ville = sc.ville
left join {{ ref('dim_canal') }} ca on ca.canal = t.canal
left join {{ ref('dim_categorie_ticket') }} ct on ct.code = t.categorie_code
left join {{ ref('dim_priorite') }} pr on pr.priorite = t.priorite
