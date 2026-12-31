-- Or : calendrier 2022-01-01 -> 2026-02-28 (période du jeu de données).
select
    d::date as date,
    extract(day from d)::int as jour,
    extract(week from d)::int as semaine_iso,
    extract(month from d)::int as mois,
    extract(quarter from d)::int as trimestre,
    extract(year from d)::int as annee,
    extract(dow from d) in (0, 6) as est_weekend
from generate_series(DATE '2022-01-01', DATE '2026-02-28', INTERVAL '1 day') d
