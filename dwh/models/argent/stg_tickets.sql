-- Argent : tickets (2 formats de date selon l'outil, catégories brutes conservées
-- pour harmonisation en dim_categorie_ticket, description masquée).
select
    id_ticket,
    case when date_ouverture like '%T%' then substr(date_ouverture, 1, 19)::timestamp
         else to_timestamp(date_ouverture, 'DD/MM/YYYY HH24:MI') end as ouvert_le,
    case when nullif(date_cloture, '') is null then null
         when date_cloture like '%T%' then substr(date_cloture, 1, 19)::timestamp
         else to_timestamp(date_cloture, 'DD/MM/YYYY HH24:MI') end as cloture_le,
    id_client,
    id_commande,
    lower(trim(canal)) as canal,
    trim(categorie) as categorie_brute,
    -- Harmonisation des catégories (16 variantes observées au profilage -> 6 codes)
    case translate(lower(trim(categorie)), 'àáâäéèêëîïôöùûüç', 'aaaaeeeeiiouuuc')
        when 'facturation' then 'FACTURATION' when 'fac' then 'FACTURATION'
        when 'livraison' then 'LIVRAISON' when 'liv' then 'LIVRAISON'
        when 'remboursement' then 'REMBOURSEMENT' when 'rmb' then 'REMBOURSEMENT'
        when 'produit defectueux' then 'PRODUIT_DEFECTUEUX'
        when 'panne produit' then 'PRODUIT_DEFECTUEUX' when 'prd' then 'PRODUIT_DEFECTUEUX'
        when 'sav' then 'SAV'
        when 'autre' then 'AUTRE' when 'divers' then 'AUTRE' when 'aut' then 'AUTRE'
        else 'AUTRE'
    end as categorie_code,
    lower(trim(priorite)) as priorite,
    {{ masque("description") }} as description_masquee,
    nullif(trim(satisfaction), '')::numeric::int as satisfaction,
    _fichier
from {{ source('raw', 'tickets') }}
