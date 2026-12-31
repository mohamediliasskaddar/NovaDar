-- Sémantique : vue annuelle du tableau de bord stratégique (les 8 KPI, définitions uniques).
-- NB : KPI-06 annuel sur annotations qualité uniquement avant le lot 6 (marqué provisoire dans l'app).
with retours as (
    select extract(year from date_vente)::int as annee,
           sum(quantite)::int as vendues,
           count(distinct id_commande)::int as commandes
    from {{ ref('fait_vente') }} group by 1
),
ret as (
    select extract(year from date_vente)::int as annee,
           sum(quantite_retournee)::int as retournees,
           sum(montant_rembourse)::bigint as rembourse_dh
    from {{ ref('fait_retour') }} group by 1
),
nps as (
    select extract(year from date_reponse)::int as annee,
           (sum(est_promoteur) - sum(est_detracteur)) * 100.0 / nullif(count(*), 0) as nps
    from {{ ref('fait_reponse_nps') }} group by 1
),
avis as (
    select extract(year from date_avis)::int as annee, avg(note_sur5) as note_moyenne
    from {{ ref('fait_avis') }} group by 1
),
liv as (
    select extract(year from c.date_vente)::int as annee,
           sum(l.est_a_temps) * 100.0 / nullif(count(*), 0) as pct_a_temps
    from {{ ref('fait_livraison') }} l
    join (select distinct on (id_commande) id_commande, date_vente
          from {{ ref('fait_vente') }} order by id_commande, num_ligne) c using (id_commande)
    where l.est_livree = 1
    group by 1
),
tix as (
    select extract(year from date_ouverture)::int as annee,
           count(*)::int as tickets,
           percentile_cont(0.5) within group (order by delai_resolution_h)
               filter (where est_clos = 1) as delai_median_h
    from {{ ref('fait_ticket') }} group by 1
)
select
    r.annee,
    ret.retournees * 100.0 / nullif(r.vendues, 0) as taux_retour_pct,          -- KPI-01
    n.nps,                                                                      -- KPI-02
    a.note_moyenne,                                                             -- KPI-03
    l.pct_a_temps,                                                              -- KPI-04
    t.delai_median_h,                                                           -- KPI-05
    null::numeric as pct_avis_negatifs_panne_provisoire,                        -- KPI-06 (lot 6)
    t.tickets * 100.0 / nullif(r.commandes, 0) as tickets_pour_100_cmd,         -- KPI-07
    ret.rembourse_dh * 100.0 / nullif(r.vendues, 0) as cout_rembourse_par_100u  -- KPI-08 (DH)
from retours r
join ret using (annee)
left join nps n using (annee)
left join avis a using (annee)
left join liv l using (annee)
left join tix t using (annee)
order by r.annee
