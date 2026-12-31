-- Sémantique (KPI-04, cube Livraison) : mois de commande x transporteur x région x canal.
with cmd as (
    select distinct on (id_commande) id_commande, date_vente
    from {{ ref('fait_vente') }} order by id_commande, num_ligne
)
select
    date_trunc('month', c.date_vente)::date as mois_commande,
    extract(year from c.date_vente)::int as annee,
    t.nom as transporteur,
    g.region,
    ca.canal,
    count(*)::int as colis_livres,
    sum(l.est_a_temps)::int as a_temps,
    sum(l.est_endommage)::int as endommages,
    sum(l.est_a_temps) * 100.0 / nullif(count(*), 0) as pct_a_temps,
    sum(l.est_endommage) * 100.0 / nullif(count(*), 0) as pct_endommages
from {{ ref('fait_livraison') }} l
join cmd c using (id_commande)
join {{ ref('dim_transporteur') }} t using (id_transporteur)
join {{ ref('dim_geo') }} g using (id_geo)
join {{ ref('dim_canal') }} ca using (id_canal)
where l.est_livree = 1
group by 1, 2, 3, 4, 5
