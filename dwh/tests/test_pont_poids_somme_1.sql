-- Table de pont : la somme des poids par verbatim doit valoir 1 (anti double comptage).
select id_verbatim, sum(poids) as somme_poids
from {{ ref('fait_theme_verbatim') }}
group by type_verbatim, id_verbatim, version_modele
having abs(sum(poids) - 1.0) > 0.001
