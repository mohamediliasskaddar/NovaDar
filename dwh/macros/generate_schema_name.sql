{% macro generate_schema_name(custom_schema_name=none, node=none) -%}
  {# Suffixe de publication atomique (_build pendant la construction, cf. orchestrer.py) #}
  {%- set suffix = env_var('NOVADAR_SCHEMA_SUFFIX', '') -%}
  {%- if custom_schema_name is none -%}
    {{ target.schema }}{{ suffix }}
  {%- else -%}
    {{ custom_schema_name }}{{ suffix }}
  {%- endif -%}
{%- endmacro %}
