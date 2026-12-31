-- A06 (DRILL-ACROSS livraison x satisfaction) — S2 2025 par transporteur.
-- Criteres alignes sur les reperes : semestre de la DATE DE COMMANDE, commandes livrees.
-- Attendu : SahelLog 70,9 % a temps (5150 colis), 4,7 % endommages ; RapidColis 94,7 % / 0,9 % ; AtlasExpress 90,7 % / 1,2 %.
with cmd as (
    select distinct on (id_commande) id_commande, date_vente, id_client_dim
    from "or".fait_vente order by id_commande, num_ligne
),
liv as (
    select t.nom as transporteur,
           count(*) as colis_livres,
           sum(l.est_a_temps) as a_temps,
           sum(l.est_endommage) as endommages
    from "or".fait_livraison l
    join "or".dim_transporteur t using (id_transporteur)
    join cmd c using (id_commande)
    where l.est_livree = 1
      and c.date_vente >= DATE '2025-07-01' and c.date_vente < DATE '2026-01-01'
    group by 1
),
nps as (
    select t.nom as transporteur,
           count(*) as reponses,
           (sum(n.est_promoteur) - sum(n.est_detracteur)) * 100.0 / nullif(count(*), 0) as nps_commandes
    from "or".fait_livraison l
    join "or".dim_transporteur t using (id_transporteur)
    join cmd c using (id_commande)
    join "or".fait_reponse_nps n using (id_commande)
    where l.est_livree = 1
      and c.date_vente >= DATE '2025-07-01' and c.date_vente < DATE '2026-01-01'
    group by 1
)
select
    liv.transporteur,
    liv.colis_livres,
    round(liv.a_temps * 100.0 / nullif(liv.colis_livres, 0), 1) as pct_a_temps,
    round(liv.endommages * 100.0 / nullif(liv.colis_livres, 0), 1) as pct_endommages,
    nps.reponses,
    round(nps.nps_commandes, 1) as nps_des_commandes_livrees
from liv left join nps using (transporteur)
order by pct_a_temps
