{# 19 cột nguồn của một chuyến, dùng để tìm dòng trùng hoàn toàn #}
{% macro trip_columns() -%}
vendor_id, pickup_datetime, dropoff_datetime, passenger_count, trip_distance, rate_code_id,
store_and_fwd_flag, pu_location_id, do_location_id, payment_type, fare_amount, extra, mta_tax,
tip_amount, tolls_amount, improvement_surcharge, total_amount, congestion_surcharge, airport_fee
{%- endmacro %}

{# Chỉ xử lý các tháng mới; full-refresh thì xử lý tất cả #}
{% macro only_new_months(column='source_file') -%}
{% if is_incremental() %}{{ column }} in (select source_file from {{ ref('months_to_load') }}){% else %}true{% endif %}
{%- endmacro %}
