-- Or : produit SCD2 sur le fournisseur uniquement (ex. Vitalis F03 -> F07 au 01/03/2025).
-- Clé stable = empreinte(sku | valide_debut). Le fait est rattaché à la version valide à sa date.
with versions as (
    select *,
           lead(valide_depuis) over (partition by sku order by valide_depuis) - 1 as valide_fin
    from {{ ref('stg_ref_produits') }}
)
select
    {{ cle_stable("sku || '|' || valide_depuis::text") }} as id_produit_dim,
    sku, ancien_code, libelle, marque, sous_categorie, categorie, code_fournisseur,
    prix_catalogue,
    valide_depuis as valide_debut,
    valide_fin,
    valide_fin is null as est_courant
from versions
union all
select -1::bigint, 'INCONNU', null, 'Inconnu', null, null, 'Inconnu', 'INCONNU',
       null, DATE '1900-01-01', null, true
