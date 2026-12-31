-- A07 — NPS par region livree, 2024 vs 2025 (composantes additives, jamais la moyenne des moyennes).
select
    case when g.region = 'Inconnu' then 'Magasin (sans ville de livraison)' else g.region end as region,
    extract(year from n.date_reponse)::int as annee,
    count(*)::int as reponses,
    round((sum(n.est_promoteur) - sum(n.est_detracteur)) * 100.0 / nullif(count(*), 0), 1) as nps
from "or".fait_reponse_nps n
join "or".dim_geo g using (id_geo)
where extract(year from n.date_reponse) in (2024, 2025)
group by 1, 2
order by 1, 2
