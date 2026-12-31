-- A08 (LAG) — Evolution mensuelle du taux de retour par categorie, ecart vs mois precedent.
-- Attendu : petit electromenager ~4,1 % en janv. 2025 -> ~9,0 % en mars 2025.
with r_agg as (
    select id_commande, num_ligne, sum(quantite_retournee) as ret
    from "or".fait_retour group by 1, 2
),
mensuel as (
    select
        date_trunc('month', v.date_vente)::date as mois,
        p.categorie,
        sum(v.quantite) as vendues,
        coalesce(sum(r.ret), 0) as retournees
    from "or".fait_vente v
    join "or".dim_produit p using (id_produit_dim)
    left join r_agg r using (id_commande, num_ligne)
    where v.date_vente >= DATE '2025-01-01' and v.date_vente < DATE '2026-01-01'
    group by 1, 2
)
select
    mois,
    categorie,
    round(retournees * 100.0 / nullif(vendues, 0), 2) as taux_retour_pct,
    lag(round(retournees * 100.0 / nullif(vendues, 0), 2)) over w as taux_mois_precedent,
    round(retournees * 100.0 / nullif(vendues, 0)
          - lag(retournees * 100.0 / nullif(vendues, 0)) over w, 2) as variation_pts
from mensuel
window w as (partition by categorie order by mois)
order by categorie, mois
