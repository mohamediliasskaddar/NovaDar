-- Argent : retours nettoyés (motifs harmonisés vers les 5 codes du référentiel).
select
    r.id_retour,
    r.id_commande,
    r.num_ligne::int as num_ligne,
    coalesce(c.sku, r.sku) as sku,
    {{ num("r.quantite") }}::int as quantite,
    r.date_retour::date as date_retour,
    case trim(r.motif)
        when 'DEFECT' then 'DEF' when 'Défectueux' then 'DEF' when '01' then 'DEF' when 'DEF' then 'DEF'
        when 'Non conforme' then 'NCD' when '02' then 'NCD' when 'NCD' then 'NCD'
        when 'Colis endommagé' then 'ABI' when '03' then 'ABI' when 'ABI' then 'ABI'
        when 'Rétractation' then 'RET' when '04' then 'RET' when 'RET' then 'RET'
        when 'Erreur commande' then 'ERR' when '05' then 'ERR' when 'ERR' then 'ERR'
        else 'INC'
    end as motif_code,
    trim(r.motif) as motif_brut,
    {{ num("r.montant") }} as montant_rembourse,
    r._fichier
from {{ source('raw', 'retours') }} r
left join {{ source('raw', 'ref_correspondance_codes_articles') }} c
  on c.ancien_code = r.sku
