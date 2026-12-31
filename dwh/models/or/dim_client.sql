-- Or : client SCD2 sur le segment de fidélité (recalcul annuel au 1er janvier).
-- Versions annuelles 2022..2026, segment absent = Standard (aucun achat l'année préc.).
with annees as (
    select generate_series(2022, 2026) as annee
),
par_annee as (
    select
        c.id_client_nat,
        a.annee,
        coalesce(s.segment, 'Standard') as segment,
        make_date(a.annee, 1, 1) as valide_debut
    from {{ ref('stg_clients') }} c
    cross join annees a
    left join {{ ref('stg_segments') }} s
      on s.id_client_nat = c.id_client_nat and s.annee_effet = a.annee
),
changements as (
    select *,
           lag(segment) over (partition by id_client_nat order by annee) as segment_prec
    from par_annee
),
versions as (
    select *,
           lead(valide_debut) over (partition by id_client_nat order by valide_debut) - 1 as valide_fin
    from changements
    where segment_prec is distinct from segment
)
select
    {{ cle_stable("v.id_client_nat || '|' || v.valide_debut::text") }} as id_client_dim,
    v.id_client_nat,
    c.ville,
    c.region,
    v.segment as segment_fidelite,
    c.date_creation,
    c.consentement_marketing,
    v.valide_debut,
    v.valide_fin,
    v.valide_fin is null as est_courant
from versions v
join {{ ref('stg_clients') }} c using (id_client_nat)
union all
select -1::bigint, 'INCONNU', null, null, 'Inconnu', null, null,
       DATE '1900-01-01', null, true
