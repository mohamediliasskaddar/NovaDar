-- Or : fait_retour, grain = retour. Rattachement produit/client/géo à la DATE DE VENTE (lot 1).
with vente_ligne as (
    select distinct on (id_commande, num_ligne) *
    from {{ ref('fait_vente') }}
    order by id_commande, num_ligne
)
select
    r.id_retour,
    r.id_commande,
    r.num_ligne,
    r.date_retour,
    coalesce(v.date_vente, r.date_retour) as date_vente,
    coalesce(v.id_produit_dim, -1) as id_produit_dim,
    coalesce(v.id_client_dim, -1) as id_client_dim,
    coalesce(v.id_geo, -1) as id_geo,
    coalesce(v.id_canal, -1) as id_canal,
    coalesce(mo.id_motif, -1) as id_motif,
    r.quantite as quantite_retournee,
    case when r.motif_code = 'DEF' then r.quantite else 0 end as quantite_defaut,
    r.montant_rembourse
from {{ ref('stg_retours') }} r
left join vente_ligne v
  on v.id_commande = r.id_commande and v.num_ligne = r.num_ligne
left join {{ ref('dim_motif_retour') }} mo on mo.code = r.motif_code
