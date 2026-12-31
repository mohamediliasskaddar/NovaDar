-- A04 (PIVOT motif x mois) — petit electromenager 2025, unites retourneees par motif de retour.
-- Attendu : le motif DEF (defectueux) quadruple en mars 2025 (32 en janv. -> 157 en mars).
select
    extract(month from r.date_vente)::int as mois,
    sum(r.quantite_retournee) filter (where mo.code = 'DEF')::int as def_defectueux,
    sum(r.quantite_retournee) filter (where mo.code = 'RET')::int as ret_retractation,
    sum(r.quantite_retournee) filter (where mo.code not in ('DEF', 'RET'))::int as autres_motifs,
    sum(r.quantite_retournee)::int as total
from "or".fait_retour r
join "or".dim_produit p using (id_produit_dim)
join "or".dim_motif_retour mo using (id_motif)
where p.categorie = 'Petit électroménager'
  and extract(year from r.date_vente) = 2025
group by 1
order by 1
