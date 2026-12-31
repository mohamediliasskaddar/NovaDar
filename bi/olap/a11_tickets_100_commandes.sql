-- A11 (indicateur avance KPI-07) — Tickets pour 100 commandes par mois (2025) et LAG.
-- Attendu : 8,4 en 2024 -> 9,4 en 2025 (annuel).
with mois as (
    select generate_series(DATE '2025-01-01', DATE '2025-12-01', INTERVAL '1 month')::date as m
),
cmd as (
    select date_trunc('month', date_vente)::date as m, count(distinct id_commande) as commandes
    from "or".fait_vente group by 1
),
tix as (
    select date_trunc('month', date_ouverture)::date as m, count(*) as tickets
    from "or".fait_ticket group by 1
)
select
    mois.m,
    coalesce(tix.tickets, 0)::int as tickets,
    coalesce(cmd.commandes, 0)::int as commandes,
    round(coalesce(tix.tickets, 0) * 100.0 / nullif(cmd.commandes, 0), 2) as tickets_pour_100_cmd,
    lag(round(coalesce(tix.tickets, 0) * 100.0 / nullif(cmd.commandes, 0), 2))
        over (order by mois.m) as mois_precedent
from mois
left join cmd using (m)
left join tix using (m)
order by mois.m
