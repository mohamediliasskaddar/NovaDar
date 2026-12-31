-- A02 (RANK / drill-down produits) — Produits >= 200 unites vendues en 2025, classes par taux de retour.
-- Attendu en tete : Blender Vitalis 800 Pro (~21,4 %), Blender Vitalis 600 (~21,3 %), Hachoir Vitalis 300 (~11,2 %).
with r_agg as (
    select id_commande, num_ligne, sum(quantite_retournee) as ret, sum(quantite_defaut) as def
    from "or".fait_retour group by 1, 2
),
agg as (
    select p.sku, p.libelle, p.categorie,
           sum(v.quantite) as vendues,
           coalesce(sum(r.ret), 0) as retournees,
           coalesce(sum(r.def), 0) as defaut
    from "or".fait_vente v
    join "or".dim_produit p using (id_produit_dim)
    left join r_agg r using (id_commande, num_ligne)
    where extract(year from v.date_vente) = 2025
    group by 1, 2, 3
    having sum(v.quantite) >= 200
)
select
    rank() over (order by retournees * 1.0 / vendues desc) as rang,
    sku, libelle, categorie, vendues::int,
    round(retournees * 100.0 / vendues, 1) as taux_retour_pct,
    round(defaut * 100.0 / nullif(vendues, 0), 1) as taux_defaut_pct
from agg
order by rang
limit 10
