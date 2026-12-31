-- A12 — Note moyenne des avis par categorie et source (conversion /10 -> /5 faite en argent).
-- Attendu 2025 : ensemble 3,67 ; petit electromenager 3,56. EchoAvis n'arrive qu'en fev. 2026.
select
    p.categorie,
    s.source,
    extract(year from a.date_avis)::int as annee,
    count(*)::int as nb_avis,
    round(avg(a.note_sur5), 2) as note_moyenne_sur_5,
    round(sum(a.est_negatif) * 100.0 / nullif(count(*), 0), 1) as pct_avis_negatifs
from "or".fait_avis a
join "or".dim_produit p using (id_produit_dim)
join "or".dim_source_avis s using (id_source)
where extract(year from a.date_avis) in (2024, 2025, 2026)
group by 1, 2, 3
order by 3 desc, 1, 2
