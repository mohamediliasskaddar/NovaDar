-- Aucun téléphone/courriel ne doit subsister dans les textes masqués de la couche argent.
select id_avis as cle, 'avis' as flux from {{ ref('stg_avis') }}
where texte_masque ~ '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
   or texte_masque ~ '(\+212[ .-]?|0)([1-9])([ .-]?[0-9]{2}){4}'
union all
select id_ticket, 'tickets' from {{ ref('stg_tickets') }}
where description_masquee ~ '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
   or description_masquee ~ '(\+212[ .-]?|0)([1-9])([ .-]?[0-9]{2}){4}'
union all
select id_reponse, 'nps' from {{ ref('stg_nps') }}
where verbatim_masque ~ '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
   or verbatim_masque ~ '(\+212[ .-]?|0)([1-9])([ .-]?[0-9]{2}){4}'
