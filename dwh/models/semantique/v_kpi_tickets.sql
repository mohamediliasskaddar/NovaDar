-- Sémantique (KPI-05/07) : tickets par mois d'ouverture x catégorie x canal.
-- Le délai médian (percentile_cont) se calcule sur les tickets clos de la maille.
select
    date_trunc('month', t.date_ouverture)::date as mois,
    extract(year from t.date_ouverture)::int as annee,
    ct.code as categorie,
    ca.canal,
    count(*)::int as tickets_ouverts,
    sum(t.est_clos)::int as tickets_clos,
    percentile_cont(0.5) within group (order by t.delai_resolution_h)
        filter (where t.est_clos = 1) as delai_median_h,
    avg(t.satisfaction) as satisfaction_moyenne,
    sum(t.est_satisfait) * 100.0 / nullif(count(t.satisfaction), 0) as pct_satisfaits
from {{ ref('fait_ticket') }} t
join {{ ref('dim_categorie_ticket') }} ct using (id_categorie_ticket)
join {{ ref('dim_canal') }} ca using (id_canal)
group by 1, 2, 3, 4
