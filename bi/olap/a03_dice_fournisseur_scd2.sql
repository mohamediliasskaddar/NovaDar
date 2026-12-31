-- A03 (DICE sur la version SCD2 du fournisseur) — taux de retour 2025 par fournisseur versionne.
-- Attendu : F07 = 20,9 % (1 670 / 7 993), autres fournisseurs ~5-6 %.
with r_agg as (
    select id_commande, num_ligne, sum(quantite_retournee) as ret
    from "or".fait_retour group by 1, 2
)
select
    p.code_fournisseur,
    sum(v.quantite)::int as unites_vendues,
    coalesce(sum(r.ret), 0)::int as unites_retournees,
    round(coalesce(sum(r.ret), 0) * 100.0 / nullif(sum(v.quantite), 0), 1) as taux_retour_pct
from "or".fait_vente v
join "or".dim_produit p using (id_produit_dim)
left join r_agg r using (id_commande, num_ligne)
where extract(year from v.date_vente) = 2025
group by 1
order by taux_retour_pct desc
