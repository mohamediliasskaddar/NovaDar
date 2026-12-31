-- A01 (ROLLUP) — Taux de retour par année et catégorie, rattache a la date de vente.
-- Attendu : 2024 = 5,2 % (92 166 u.), 2025 = 6,8 % (102 195 u.), petit electromenager 4,6 % -> 8,6 %.
with r_agg as (
    select id_commande, num_ligne, sum(quantite_retournee) as ret
    from "or".fait_retour group by 1, 2
)
select
    extract(year from v.date_vente)::int as annee,
    coalesce(p.categorie, 'Toutes categories') as categorie,
    sum(v.quantite)::int as unites_vendues,
    coalesce(sum(r.ret), 0)::int as unites_retournees,
    round(coalesce(sum(r.ret), 0) * 100.0 / nullif(sum(v.quantite), 0), 2) as taux_retour_pct
from "or".fait_vente v
join "or".dim_produit p using (id_produit_dim)
left join r_agg r using (id_commande, num_ligne)
group by rollup (extract(year from v.date_vente)::int, p.categorie)
order by annee nulls last, taux_retour_pct desc
