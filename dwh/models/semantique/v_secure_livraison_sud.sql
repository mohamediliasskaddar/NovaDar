{{ config(materialized='view', grants={'select': ['resp_sud']}) }}
-- Sécurité par région (lot 5) : le rôle resp_sud n'a de GRANT que sur cette vue filtrée.
select * from {{ ref('v_kpi_livraison') }}
where region = 'Sud'
