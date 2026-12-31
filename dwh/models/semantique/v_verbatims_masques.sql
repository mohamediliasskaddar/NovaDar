-- Sémantique : verbatims masqués unifiés (avis, tickets, NPS) pour la recherche de l'assistant.
-- Les thèmes proviennent du pont (version classifieur du lot 6, sinon annotations).
with themes as (
    select type_verbatim, id_verbatim,
           string_agg(distinct th.code_theme, ', ' order by th.code_theme) as themes
    from {{ ref('fait_theme_verbatim') }} ft
    join {{ ref('dim_theme') }} th using (id_theme)
    group by 1, 2
)
select 'avis'::text as type_verbatim, a.id_avis, a.date_avis as date_verbatim,
       p.sku, g.region, null::text as canal,
       a.note_sur5::int as note, s.texte_masque, coalesce(t.themes, '') as themes,
       to_tsvector('simple', s.texte_masque) as texte_tsv
from {{ ref('fait_avis') }} a
join {{ ref('stg_avis') }} s using (id_avis)
join {{ ref('dim_produit') }} p using (id_produit_dim)
join {{ ref('dim_geo') }} g using (id_geo)
left join themes t on t.type_verbatim = 'avis' and t.id_verbatim = a.id_avis
where a.a_texte = 1

union all
select 'ticket', t.id_ticket, t.ouvert_le::date, null, g.region, ca.canal,
       t.satisfaction, t.description_masquee, coalesce(th.themes, ''),
       to_tsvector('simple', t.description_masquee)
from {{ ref('stg_tickets') }} t
join {{ ref('fait_ticket') }} f using (id_ticket)
join {{ ref('dim_geo') }} g using (id_geo)
join {{ ref('dim_canal') }} ca using (id_canal)
left join themes th on th.type_verbatim = 'ticket' and th.id_verbatim = t.id_ticket
where t.description_masquee <> ''

union all
select 'nps', n.id_reponse, n.date_reponse, null, g.region, ca.canal,
       n.score, n.verbatim_masque, coalesce(th.themes, ''),
       to_tsvector('simple', n.verbatim_masque)
from {{ ref('stg_nps') }} n
join {{ ref('fait_reponse_nps') }} f using (id_reponse)
join {{ ref('dim_geo') }} g using (id_geo)
join {{ ref('dim_canal') }} ca using (id_canal)
left join themes th on th.type_verbatim = 'nps' and th.id_verbatim = n.id_reponse
where n.verbatim_masque <> ''
