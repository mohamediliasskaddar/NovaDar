-- Argent : référentiel produits (versions fournisseur datées : valide_depuis).
select
    sku,
    ancien_code,
    libelle,
    categorie,
    sous_categorie,
    marque,
    fournisseur as code_fournisseur,
    {{ num("prix_catalogue") }} as prix_catalogue,
    valide_depuis::date as valide_depuis
from {{ source('raw', 'ref_produits') }}
