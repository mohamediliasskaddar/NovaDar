-- Échoue (retourne 1 ligne) si les repères de validation 2024/2025 ne sont pas retrouvés.
with v as (
    select extract(year from date_vente)::int as annee, sum(quantite) as unites,
           count(distinct id_commande) as commandes
    from {{ ref('fait_vente') }} group by 1
),
r as (
    select extract(year from date_vente)::int as annee, sum(quantite_retournee) as ret
    from {{ ref('fait_retour') }} group by 1
),
n as (
    select extract(year from date_reponse)::int as annee,
           (sum(est_promoteur) - sum(est_detracteur)) * 100.0 / count(*) as nps
    from {{ ref('fait_reponse_nps') }} group by 1
)
select
    (select unites from v where annee = 2025) as unites_2025_attendu_102195,
    (select commandes from v where annee = 2025) as commandes_2025_attendu_66140,
    (select ret * 100.0 / unites from v join r using (annee) where annee = 2024) as taux_2024_attendu_5_2,
    (select ret * 100.0 / unites from v join r using (annee) where annee = 2025) as taux_2025_attendu_6_8,
    (select nps from n where annee = 2024) as nps_2024_attendu_39_9,
    (select nps from n where annee = 2025) as nps_2025_attendu_36_6
where (select unites from v where annee = 2025) is distinct from 102195
   or (select commandes from v where annee = 2025) is distinct from 66140
   or abs((select ret * 100.0 / unites from v join r using (annee) where annee = 2024) - 5.2) > 0.15
   or abs((select ret * 100.0 / unites from v join r using (annee) where annee = 2025) - 6.8) > 0.15
   or abs((select nps from n where annee = 2024) - 39.9) > 0.15
   or abs((select nps from n where annee = 2025) - 36.6) > 0.15
