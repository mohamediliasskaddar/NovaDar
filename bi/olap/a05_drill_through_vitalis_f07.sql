-- A05 (DRILL-THROUGH) — de l'agregat aux lignes : retours DEF de la gamme Vitalis sous F07.
-- Attendu : 1 603 unites retournees pour defaut ; population non retournee F07 = 7 489 unites.
select
    sum(r.quantite_defaut)::int as unites_defaut_vitalis_f07,
    count(distinct r.id_retour) as lignes_retour
from "or".fait_retour r
join "or".dim_produit p using (id_produit_dim)
where p.code_fournisseur = 'F07'
  and p.sku in ('PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300');

select
    (select sum(v.quantite) from "or".fait_vente v join "or".dim_produit p using (id_produit_dim)
      where p.code_fournisseur = 'F07' and p.sku in ('PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300'))
    -
    (select sum(r.quantite_retournee) from "or".fait_retour r join "or".dim_produit p using (id_produit_dim)
      where p.code_fournisseur = 'F07' and p.sku in ('PEM-BLD-600', 'PEM-BLD-800', 'PEM-HAC-300'))
    as unites_vendues_non_retournees_f07;

select r.id_retour, r.id_commande, p.sku, r.date_vente, r.date_retour, g.region, r.montant_rembourse
from "or".fait_retour r
join "or".dim_produit p using (id_produit_dim)
join "or".dim_geo g using (id_geo)
where p.code_fournisseur = 'F07' and r.quantite_defaut > 0
order by r.date_retour
limit 5
