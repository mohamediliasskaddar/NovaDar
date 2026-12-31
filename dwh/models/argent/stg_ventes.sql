-- Argent : ventes nettoyées (codes article traduits, nombres décimaux, dates).
select
    v.id_commande,
    v.num_ligne::int as num_ligne,
    v.date_commande::date as date_vente,
    v.id_client,
    lower(trim(v.canal)) as canal,
    nullif(trim(v.magasin), '') as magasin,
    v.ville_livraison,
    coalesce(c.sku, v.sku) as sku,
    {{ num("v.quantite") }}::int as quantite,
    {{ num("v.prix_unitaire") }} as prix_unitaire,
    {{ num("v.remise_pct") }} as remise_pct,
    v._fichier
from {{ source('raw', 'ventes') }} v
left join {{ source('raw', 'ref_correspondance_codes_articles') }} c
  on c.ancien_code = v.sku
