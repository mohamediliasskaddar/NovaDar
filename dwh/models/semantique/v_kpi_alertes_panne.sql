-- Sémantique (KPI-06, avancé) : part des avis négatifs « panne » par produit et semaine glissante 4 sem.
-- Au lot 5, le pont ne contient que les annotations qualité (pré-2025) : indicateur provisoire,
-- il sera alimenté par le classifieur du lot 6 sur tous les avis (même définition).
with hebdo as (
    select
        date_trunc('week', a.date_avis)::date as semaine,
        p.sku, p.libelle,
        sum(ft.poids) filter (where th.code_theme = 'QUAL_PANNE') as poids_panne,
        sum(ft.poids) as poids_negatifs_total
    from {{ ref('fait_theme_verbatim') }} ft
    join {{ ref('fait_avis') }} a on a.id_avis = ft.id_verbatim
    join {{ ref('dim_theme') }} th using (id_theme)
    join {{ ref('dim_produit') }} p on p.id_produit_dim = a.id_produit_dim
    where ft.type_verbatim = 'avis' and a.est_negatif = 1
    group by 1, 2, 3
)
select
    semaine, sku, libelle,
    coalesce(poids_panne, 0) as avis_negatifs_panne_ponderes,
    poids_negatifs_total as avis_negatifs_ponderes,
    coalesce(poids_panne, 0) * 100.0 / nullif(poids_negatifs_total, 0) as pct_panne,
    sum(coalesce(poids_panne, 0)) over w / nullif(sum(poids_negatifs_total) over w, 0) * 100 as pct_panne_4sem_glissantes
from hebdo
window w as (partition by sku order by semaine
             rows between 3 preceding and current row)
