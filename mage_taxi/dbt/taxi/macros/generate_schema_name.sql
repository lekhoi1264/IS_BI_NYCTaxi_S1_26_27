{# Dùng đúng tên schema đã khai báo (dds, olap) thay vì main_dds, main_olap #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ (custom_schema_name or target.schema) | trim }}
{%- endmacro %}
