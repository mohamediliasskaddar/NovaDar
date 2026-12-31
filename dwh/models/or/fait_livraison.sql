-- Or : fait_livraison, grain = commande (instantané cumulatif, rôles de date).
with pivot as (
    select
        id_commande,
        min(ts_evenement::date) filter (where evenement = 'expedie') as date_expedition,
        min(ts_evenement::date) filter (where evenement = 'livre') as date_livraison,
        min(date_promise) as date_promise,
        min(transporteur) as transporteur,
        bool_or(etat_colis ilike '%endommag%') as endommage,
        bool_or(evenement = 'livre') as livree
    from {{ ref('stg_livraisons') }}
    group by id_commande
),
vente_cmd as (
    select distinct on (id_commande) id_commande, id_client_dim, id_geo, id_canal
    from {{ ref('fait_vente') }}
    order by id_commande, num_ligne
)
select
    p.id_commande,
    p.date_expedition,
    p.date_promise,
    p.date_livraison,
    coalesce(t.id_transporteur, -1) as id_transporteur,
    coalesce(v.id_geo, -1) as id_geo,
    coalesce(v.id_canal, -1) as id_canal,
    coalesce(v.id_client_dim, -1) as id_client_dim,
    p.livree::int as est_livree,
    case when p.livree and p.date_livraison <= p.date_promise then 1 else 0 end as est_a_temps,
    coalesce(p.endommage, false)::int as est_endommage,
    (p.date_livraison - p.date_expedition) as delai_livraison_jours
from pivot p
left join vente_cmd v using (id_commande)
left join {{ ref('dim_transporteur') }} t on t.nom = p.transporteur
