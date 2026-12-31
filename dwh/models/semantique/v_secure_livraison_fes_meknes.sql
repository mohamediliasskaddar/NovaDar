{{ config(materialized='view', grants={'select': ['resp_fes_meknes']}) }}
-- Sécurité par région (lot 5) : le rôle resp_fes_meknes n'a de GRANT que sur cette vue filtrée.
select * from {{ ref('v_kpi_livraison') }}
where region = 'Fès-Meknès'
