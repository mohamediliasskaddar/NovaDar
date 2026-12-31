-- SCD2 fournisseur : Blender Vitalis 600 — F03 (toutes années avant le 01/03/2025) 311 retours / 6 557 vendus ;
-- F07 (depuis le 01/03/2025, jeu complet) 605 / 2 637. Échoue tant que les nuits 2026 ne sont pas chargées.
with agg as (
    select p.code_fournisseur,
           sum(v.quantite) as vendues,
           coalesce(sum(r.quantite_retournee), 0) as retournees
    from {{ ref('fait_vente') }} v
    join {{ ref('dim_produit') }} p using (id_produit_dim)
    left join {{ ref('fait_retour') }} r
      on r.id_commande = v.id_commande and r.num_ligne = v.num_ligne
    where p.sku = 'PEM-BLD-600'
    group by 1
)
select * from agg
where (code_fournisseur = 'F03' and (vendues <> 6557 or retournees <> 311))
   or (code_fournisseur = 'F07' and (vendues <> 2637 or retournees <> 605))
   or code_fournisseur not in ('F03', 'F07')
union all
select 'MANQUANT', 0, 0
where (select count(*) from agg where code_fournisseur = 'F03') = 0
   or (select count(*) from agg where code_fournisseur = 'F07') = 0
