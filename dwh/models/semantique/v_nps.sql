-- Sémantique : NPS annuel depuis ses composantes additives.
select
    extract(year from date_reponse)::int as annee,
    count(*)::int as reponses,
    sum(est_promoteur)::int as promoteurs,
    sum(est_detracteur)::int as detracteurs,
    (sum(est_promoteur) - sum(est_detracteur)) * 100.0 / nullif(count(*), 0) as nps
from {{ ref('fait_reponse_nps') }}
group by 1
