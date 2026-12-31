{# Clé de substitution SCD2 stable : empreinte (clé naturelle | début de version). #}
{% macro cle_stable(expr) %}
    (('x' || substr(md5({{ expr }}), 1, 15))::bit(64)::bigint)
{% endmacro %}

{# Nombre décimal depuis texte brut (virgule française possible) #}
{% macro num(col) %}
    nullif(regexp_replace({{ col }}, ',', '.', 'g'), '')::numeric
{% endmacro %}

{# Masquage des données personnelles dans les textes libres (avant tout usage aval) #}
{% macro masque(col) %}
    regexp_replace(
      regexp_replace({{ col }},
        '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', '[COURRIEL]', 'g'),
      '(\+212[ .-]?|0)([1-9])([ .-]?[0-9]{2}){4}', '[TÉLÉPHONE]', 'g')
{% endmacro %}
