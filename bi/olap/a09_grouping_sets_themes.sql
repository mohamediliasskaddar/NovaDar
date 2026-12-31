-- A09 (GROUPING SETS + table de pont) — Avis negatifs repartis par theme (poids du pont pondéré),
-- par categorie et croises. Au lot 3/4, le pont ne contient que les avis annotés par l'équipe
-- qualité (échantillon pré-2025) ; la même requête sur 2025 donnera les thèmes du classifieur au lot 6.
select
    coalesce(th.code_theme, 'TOTAL') as theme,
    coalesce(p.categorie, 'Toutes categories') as categorie,
    round(sum(ft.poids), 1) as avis_negatifs_ponderes,
    count(*) as lignes_verbatims_themes
from "or".fait_theme_verbatim ft
join "or".fait_avis a on a.id_avis = ft.id_verbatim
join "or".dim_theme th using (id_theme)
join "or".dim_produit p on p.id_produit_dim = a.id_produit_dim
where ft.type_verbatim = 'avis' and a.est_negatif = 1
group by grouping sets ((th.code_theme), (p.categorie), (th.code_theme, p.categorie), ())
order by theme, categorie
