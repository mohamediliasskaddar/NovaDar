-- Argent : avis dédoublonnés (commande+produit+texte), notes converties /5, textes masqués.
with dedup as (
    select *,
           row_number() over (
               partition by id_commande, sku, texte
               order by id_avis
           ) as rn
    from {{ source('raw', 'avis') }}
)
select
    id_avis,
    date_avis::date as date_avis,
    lower(trim(source)) as source,
    id_commande,
    coalesce(c.sku, a.sku) as sku,
    id_client,
    {{ num("a.note") }} * 5 / nullif({{ num("a.echelle") }}, 0) as note_sur5,
    {{ masque("a.titre") }} as titre_masque,
    {{ masque("a.texte") }} as texte_masque,
    (texte <> '')::int as a_texte,
    a._fichier
from dedup a
left join {{ source('raw', 'ref_correspondance_codes_articles') }} c
  on c.ancien_code = a.sku
where rn = 1
