-- Argent : clients canoniques (1 ligne par client rapproché), coordonnées pseudonymisées hashing.
select
    m.id_client_source as id_client_nat,
    c.ville,
    v.region,
    c.date_creation::date as date_creation,
    (lower(trim(c.consentement_marketing)) in ('true', '1', 'oui')) as consentement_marketing,
    substr(md5(lower(trim(c.email))), 1, 16) as email_hash,      -- jamais le courriel en clair en argent/or
    substr(md5(c.telephone), 1, 16) as telephone_hash
from {{ ref('int_client_mdm') }} m
join {{ source('raw', 'clients') }} c on c.id_client = m.id_client_source
left join {{ source('raw', 'ref_villes') }} v on v.ville = c.ville
where m.est_fiche_conservee
