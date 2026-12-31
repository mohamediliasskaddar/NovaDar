-- Argent : lignes rejetées / signalées (jamais corrigées dans les sources).
select 'ventes' as flux, id_commande || '/' || num_ligne::text as cle,
       'sku inconnu après correspondance des codes article' as motif, _fichier
from {{ ref('stg_ventes') }}
where sku not in (select sku from {{ ref('stg_ref_produits') }})

union all
select 'retours', id_retour, 'motif non reconnu (INC)', _fichier
from {{ ref('stg_retours') }} where motif_code = 'INC'

union all
select 'avis', id_avis, 'note convertie hors [1,5]', _fichier
from {{ ref('stg_avis') }} where note_sur5 is null or note_sur5 not between 1 and 5

union all
select 'tickets', id_ticket, 'satisfaction hors [1,5]', _fichier
from {{ ref('stg_tickets') }} where satisfaction is not null and satisfaction not between 1 and 5

union all
select 'livraisons', id_commande, 'événement inconnu: ' || evenement, _fichier
from {{ ref('stg_livraisons') }}
where evenement not in ('expedie', 'echec_livraison', 'livre', 'expédié', 'livré')
