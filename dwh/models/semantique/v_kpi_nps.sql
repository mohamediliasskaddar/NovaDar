-- Sémantique (KPI-02) : NPS décomposé (mois x région x canal x segment de fidélité versionné).
-- Le NPS se calcule au niveau demandé : (promoteurs − détracteurs) ÷ réponses.
select
    date_trunc('month', n.date_reponse)::date as mois,
    extract(year from n.date_reponse)::int as annee,
    g.region,
    ca.canal,
    cl.segment_fidelite,
    count(*)::int as reponses,
    sum(n.est_promoteur)::int as promoteurs,
    sum(n.est_passif)::int as passifs,
    sum(n.est_detracteur)::int as detracteurs,
    (sum(n.est_promoteur) - sum(n.est_detracteur)) * 100.0 / nullif(count(*), 0) as nps
from {{ ref('fait_reponse_nps') }} n
join {{ ref('dim_geo') }} g using (id_geo)
join {{ ref('dim_canal') }} ca using (id_canal)
join {{ ref('dim_client') }} cl using (id_client_dim)
group by 1, 2, 3, 4, 5
