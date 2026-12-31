{{ config(materialized='materialized_view') }}
-- Agrégat matérialisé (lot 4) : livraisons par mois de commande x transporteur x région.
with cmd as (
    select distinct on (id_commande) id_commande, date_vente
    from {{ ref('fait_vente') }} order by id_commande, num_ligne
)
select
    date_trunc('month', c.date_vente)::date as mois_commande,
    t.nom as transporteur,
    g.region,
    count(*)::int as colis_livres,
    sum(l.est_a_temps)::int as a_temps,
    sum(l.est_endommage)::int as endommages,
    sum(l.est_a_temps) * 100.0 / nullif(count(*), 0) as pct_a_temps
from {{ ref('fait_livraison') }} l
join cmd c using (id_commande)
join {{ ref('dim_transporteur') }} t using (id_transporteur)
join {{ ref('dim_geo') }} g using (id_geo)
where l.est_livree = 1
group by 1, 2, 3
