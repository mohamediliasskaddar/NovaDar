{{ config(materialized='view', grants={'select': ['resp_oriental']}) }}
-- Sécurité par région (lot 5) : le rôle resp_oriental n'a de GRANT que sur cette vue filtrée.
select * from {{ ref('v_kpi_livraison') }}
where region = 'Oriental'
