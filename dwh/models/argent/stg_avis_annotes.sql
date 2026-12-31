-- Argent : avis annotés par l'équipe qualité (3 000), thèmes éclatés (lot 6 remplacera par le classifieur).
select
    id_avis,
    {{ masque("texte") }} as texte_masque,
    themes,
    polarite,
    string_to_array(themes, '|') as themes_liste,
    cardinality(string_to_array(themes, '|')) as nb_themes
from {{ source('raw', 'avis_annotes') }}
