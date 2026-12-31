-- Bornes métier (remplace accepted_range, absent de dbt 1.13) : notes /5 et poids du pont.
select id_avis as cle, 'note_sur5 hors [1,5]: ' || note_sur5::text as detail
from {{ ref('fait_avis') }} where note_sur5 not between 1 and 5
union all
select id_verbatim, 'poids hors (0,1]: ' || poids::text
from {{ ref('fait_theme_verbatim') }} where poids <= 0 or poids > 1
union all
select id_reponse, 'score NPS hors [0,10]'
from {{ ref('fait_reponse_nps') }} where score not between 0 and 10
