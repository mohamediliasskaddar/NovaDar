-- Sémantique : taux de retour annuel (définition unique, lot 5 complètera le catalogue).
select
    extract(year from v.date_vente)::int as annee,
    sum(v.quantite)::int as unites_vendues,
    coalesce(sum(r.quantite_retournee), 0)::int as unites_retournees,
    coalesce(sum(r.quantite_retournee), 0) * 100.0 / nullif(sum(v.quantite), 0) as taux_retour_pct
from {{ ref('fait_vente') }} v
left join {{ ref('fait_retour') }} r
  on r.id_commande = v.id_commande and r.num_ligne = v.num_ligne
group by 1
