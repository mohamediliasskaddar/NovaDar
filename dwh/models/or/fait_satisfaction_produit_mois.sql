-- Or : instantané périodique produit x mois (dérivé des autres faits).
with cles as (
    select id_produit_dim, date_trunc('month', date_vente)::date as date_mois from {{ ref('fait_vente') }}
    union select id_produit_dim, date_trunc('month', date_vente)::date from {{ ref('fait_retour') }}
    union select id_produit_dim, date_trunc('month', date_avis)::date from {{ ref('fait_avis') }}
)
select
    k.id_produit_dim,
    k.date_mois,
    coalesce((select sum(quantite) from {{ ref('fait_vente') }} v
              where v.id_produit_dim = k.id_produit_dim
                and date_trunc('month', v.date_vente)::date = k.date_mois), 0)::int as unites_vendues,
    coalesce((select sum(quantite_retournee) from {{ ref('fait_retour') }} r
              where r.id_produit_dim = k.id_produit_dim
                and date_trunc('month', r.date_vente)::date = k.date_mois), 0)::int as unites_retournees,
    coalesce((select count(*) from {{ ref('fait_avis') }} a
              where a.id_produit_dim = k.id_produit_dim
                and date_trunc('month', a.date_avis)::date = k.date_mois), 0)::int as nb_avis,
    coalesce((select sum(est_negatif) from {{ ref('fait_avis') }} a
              where a.id_produit_dim = k.id_produit_dim
                and date_trunc('month', a.date_avis)::date = k.date_mois), 0)::int as nb_avis_negatifs
from cles k
where k.id_produit_dim <> -1
