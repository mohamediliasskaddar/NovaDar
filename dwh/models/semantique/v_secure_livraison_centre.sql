{{ config(materialized='view', grants={'select': ['resp_centre']}) }}
-- Sécurité par région (lot 5) : le rôle resp_centre n'a de GRANT que sur cette vue filtrée.
select * from {{ ref('v_kpi_livraison') }}
where region = 'Centre'
