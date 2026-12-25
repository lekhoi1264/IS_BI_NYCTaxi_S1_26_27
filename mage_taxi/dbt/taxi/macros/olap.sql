{# Tổng mọi stored measure. Ép kiểu để Parquet không ra kiểu 128-bit mà Power BI đọc không chuẩn #}
{% macro sum_measures(columns) -%}
{%- set counts = ['trip_count', 'passenger_count', 'valid_trip_count'] -%}
{%- for c in columns %}
    cast(coalesce(sum({{ c }}), 0) as {{ 'bigint' if c in counts else 'decimal(18,2)' }}) as {{ c }}{{ ',' if not loop.last }}
{%- endfor %}
{%- endmacro %}

{% macro all_measures() -%}
{{ sum_measures(['trip_count', 'passenger_count', 'total_amount', 'fare_amount', 'extra', 'mta_tax', 'tip_amount',
    'tolls_amount', 'improvement_surcharge', 'congestion_surcharge', 'airport_fee', 'other_amount',
    'trip_distance', 'trip_duration_min', 'valid_trip_count', 'valid_distance', 'valid_duration_min',
    'card_tip_amount', 'card_fare_amount']) }}
{%- endmacro %}

{# Khóa ngày của mùng 1 đầu tháng, để bảng mức tháng vẫn nối được với DIM_DATE #}
{% macro month_key(date_key) -%}
cast({{ date_key }} // 100 * 100 + 1 as integer)
{%- endmacro %}
