-- Or : fait_reponse_nps, grain = réponse. Composantes additives du NPS (jamais la moyenne des scores).
select
    n.id_reponse,
    n.date_reponse,
    coalesce(cl.id_client_dim, -1) as id_client_dim,
    coalesce(v.id_geo, -1) as id_geo,
    coalesce(v.id_canal, -1) as id_canal,
    n.id_commande,
    n.score,
    (n.score >= 9)::int as est_promoteur,
    (n.score between 7 and 8)::int as est_passif,
    (n.score <= 6)::int as est_detracteur
from {{ ref('stg_nps') }} n
left join {{ ref('int_client_mdm') }} m on m.id_client_source = n.id_client
left join {{ ref('dim_client') }} cl
  on cl.id_client_nat = coalesce(m.id_client_nat, n.id_client)
 and n.date_reponse between cl.valide_debut and coalesce(cl.valide_fin, DATE '9999-12-31')
left join (select distinct on (id_commande) id_commande, id_geo, id_canal from {{ ref('fait_vente') }} order by id_commande, num_ligne) v
  using (id_commande)
