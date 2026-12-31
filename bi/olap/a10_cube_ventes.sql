-- A10 (CUBE) — Ventes par categorie x canal x annee (tous les niveaux d'agregation).
with r_agg as (
    select id_commande, num_ligne, sum(quantite_retournee) as ret, sum(quantite_defaut) as def
    from "or".fait_retour group by 1, 2
)
select
    coalesce(p.categorie, 'TOUTES') as categorie,
    coalesce(c.canal, 'TOUS') as canal,
    coalesce(extract(year from v.date_vente)::text, 'TOUTES') as annee,
    sum(v.quantite)::int as unites_vendues,
    coalesce(sum(r.ret), 0)::int as unites_retournees,
    round(sum(v.montant_net))::bigint as montant_net_dh
from "or".fait_vente v
join "or".dim_produit p using (id_produit_dim)
join "or".dim_canal c using (id_canal)
left join r_agg r using (id_commande, num_ligne)
group by cube (p.categorie, c.canal, extract(year from v.date_vente)::text)
having sum(v.quantite) > 5000
order by annee desc, categorie, canal
limit 40
