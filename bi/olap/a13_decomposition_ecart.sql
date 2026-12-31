-- A13 (decomposition d'ecart) — Hausse des unites retournees 2024 -> 2025 : effet volume vs effet taux.
-- Attendu : total +2 087 ; volume +516 ; taux Vitalis +1 280 (~61 %) ; taux autres +291.
with r_agg as (
    select id_commande, num_ligne, sum(quantite_retournee) as ret
    from "or".fait_retour group by 1, 2
),
grp as (
    select
        case when p.sku in ('PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300')
             then 'Gamme Vitalis' else 'Autres produits' end as groupe,
        extract(year from v.date_vente)::int as annee,
        sum(v.quantite) as vendues,
        coalesce(sum(r.ret), 0) as retournees
    from "or".fait_vente v
    join "or".dim_produit p using (id_produit_dim)
    left join r_agg r using (id_commande, num_ligne)
    where extract(year from v.date_vente) in (2024, 2025)
    group by 1, 2
),
pivot as (
    select groupe,
           max(vendues) filter (where annee = 2024) as v24,
           max(vendues) filter (where annee = 2025) as v25,
           max(retournees) filter (where annee = 2024) as r24,
           max(retournees) filter (where annee = 2025) as r25
    from grp group by 1
)
select
    groupe,
    r24::int as retours_2024,
    r25::int as retours_2025,
    ((v25 - v24) * (r24 * 1.0 / nullif(v24, 0)))::numeric(10,1) as effet_volume,
    (v25 * (r25 * 1.0 / nullif(v25, 0) - r24 * 1.0 / nullif(v24, 0)))::numeric(10,1) as effet_taux,
    ((r25 - r24) - (v25 - v24) * (r24 * 1.0 / nullif(v24, 0))
       - v25 * (r25 * 1.0 / nullif(v25, 0) - r24 * 1.0 / nullif(v24, 0)))::numeric(10,1) as residu
from pivot
union all
select 'TOTAL',
       (select sum(r24) from pivot)::int,
       (select sum(r25) from pivot)::int,
       ((select sum(v25) from pivot) - (select sum(v24) from pivot))
         * ((select sum(r24) from pivot) * 1.0 / (select sum(v24) from pivot)),
       (select sum(v25 * (r25 * 1.0 / nullif(v25, 0) - r24 * 1.0 / nullif(v24, 0))) from pivot),
       null
order by 1
