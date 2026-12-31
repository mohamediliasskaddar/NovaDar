-- A14 (drill-across NPS x ventes) — NPS 2025 des commandes contenant un produit Vitalis F07 vs autres.
-- Attendu : 17,5 (commandes Vitalis F07) contre 38,7 (autres).
with cmd_vitalis_f07 as (
    select distinct v.id_commande
    from "or".fait_vente v
    join "or".dim_produit p using (id_produit_dim)
    where p.code_fournisseur = 'F07'
      and p.sku in ('PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300')
)
select
    case when n.id_commande in (select id_commande from cmd_vitalis_f07)
         then 'Commandes Vitalis F07' else 'Autres commandes' end as population,
    count(*) as reponses,
    round((sum(n.est_promoteur) - sum(n.est_detracteur)) * 100.0 / nullif(count(*), 0), 1) as nps
from "or".fait_reponse_nps n
where extract(year from n.date_reponse) = 2025
group by 1
order by 1
