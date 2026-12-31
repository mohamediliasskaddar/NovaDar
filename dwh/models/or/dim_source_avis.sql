select -1::smallint as id_source, 'inconnu'::text as source
union all
select 1::smallint, 'site' union all select 2::smallint, 'echoavis'
