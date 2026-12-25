{{ config(materialized='incremental', incremental_strategy='append',
          pre_hook="{% if is_incremental() %}delete from {{ this }} where source_file in (select source_file from {{ ref('months_to_load') }}){% endif %}",
          post_hook="insert or replace into {{ source('etl', 'dds_load') }}
                     select right(source_name, 7), lset from {{ source('etl', 'metadata') }}
                     where source_name like 'yellow_%' and lset is not null") }}
-- depends_on: {{ ref('months_to_load') }}
-- Grain: một bản ghi chuyến đi đã làm sạch. Nạp tăng dần theo tháng của file nguồn.
with src as (
    select s.*,
        cast(s.fare_amount as decimal(10,2))           as fare,
        cast(s.extra as decimal(10,2))                 as extra_,
        cast(s.mta_tax as decimal(10,2))               as mta,
        cast(s.tip_amount as decimal(10,2))            as tip,
        cast(s.tolls_amount as decimal(10,2))          as tolls,
        cast(s.improvement_surcharge as decimal(10,2)) as improvement,
        cast(s.congestion_surcharge as decimal(10,2))  as congestion,
        cast(s.airport_fee as decimal(10,2))           as airport,
        cast(s.total_amount as decimal(10,2))          as total,
        cast(s.trip_distance as decimal(10,2))         as miles,
        epoch(s.dropoff_datetime) - epoch(s.pickup_datetime) as seconds,
        s.total_amount < 0                             as is_adjustment
    from {{ source('stage', 'trips_raw') }} s
    anti join {{ ref('trips_reject') }} r
      on r.source_file = s.source_file and r.source_row = s.source_row
    where {{ only_new_months('s.source_file') }}
),

checked as (
    select *,
        -- QU10. Tốc độ = dặm / (giây / 3600), viết dạng nhân để không chia cho 0
        not is_adjustment
            and miles > 0 and miles <= {{ var('max_valid_miles') }}
            and seconds > 0 and seconds <= {{ var('max_valid_hours') }} * 3600
            and trip_distance * 3600 <= {{ var('max_valid_mph') }} * seconds as is_valid
    from src
)

select
    -- Khóa thay thế ổn định: (số thứ tự tháng của file) x 10.000.000 + vị trí dòng trong file.
    -- Nạp lại một tháng vẫn ra đúng khóa cũ.
    cast(((cast(left(c.source_file, 4) as integer) - 2023) * 12 + cast(right(c.source_file, 2) as integer))
         * 10000000 + c.source_row + 1 as bigint)                            as trip_key,

    cast(strftime(c.pickup_datetime, '%Y%m%d') as integer)                   as pickup_date_key,
    cast(hour(c.pickup_datetime) as tinyint)                                 as pickup_time_key,
    case when c.dropoff_datetime < date '{{ var("dim_date_to") }}' + 1
         then cast(strftime(c.dropoff_datetime, '%Y%m%d') as integer)
         else -1 end                                                         as dropoff_date_key,
    cast(hour(c.dropoff_datetime) as tinyint)                                as dropoff_time_key,
    cast(coalesce(pu.location_key, -1) as smallint)                                      as pickup_location_key,
    cast(coalesce(dz.location_key, -1) as smallint)                                      as dropoff_location_key,
    coalesce(v.vendor_key, -1)                                               as vendor_key,
    coalesce(p.payment_type_key, p5.payment_type_key)                        as payment_type_key,
    coalesce(r.rate_code_key, r99.rate_code_key)                             as rate_code_key,
    coalesce(g.passenger_group_key, -1)                                      as passenger_group_key,
    b.distance_band_key,
    fl.trip_flag_key,

    c.pickup_datetime,
    c.dropoff_datetime,
    c.source_file,

    cast(if(c.is_adjustment, 0, 1) as tinyint)                               as trip_count,
    cast(if(not c.is_adjustment and g.passenger_group_key is not null,
            c.passenger_count, null) as tinyint)                             as passenger_count,
    c.total                                                                  as total_amount,
    c.fare                                                                   as fare_amount,
    c.extra_                                                                 as extra,
    c.mta                                                                    as mta_tax,
    c.tip                                                                    as tip_amount,
    c.tolls                                                                  as tolls_amount,
    c.improvement                                                            as improvement_surcharge,
    c.congestion                                                             as congestion_surcharge,
    c.airport                                                                as airport_fee,
    cast(c.total - c.fare - c.extra_ - c.mta - c.tip - c.tolls - c.improvement
         - coalesce(c.congestion, 0) - coalesce(c.airport, 0) as decimal(10,2)) as other_amount,
    c.miles                                                                  as trip_distance,
    cast(c.seconds / 60.0 as decimal(12,2))                                  as trip_duration_min,
    cast(if(c.is_valid, 1, 0) as tinyint)                                    as valid_trip_count,
    if(c.is_valid, c.miles, 0)::decimal(10,2)                                as valid_distance,
    cast(if(c.is_valid, c.seconds / 60.0, 0) as decimal(12,2))               as valid_duration_min,
    if(c.payment_type = 1 and c.fare > 0, c.tip, 0)::decimal(10,2)           as card_tip_amount,
    if(c.payment_type = 1 and c.fare > 0, c.fare, 0)::decimal(10,2)          as card_fare_amount
from checked c
left join {{ ref('dim_location') }} pu on pu.location_id = c.pu_location_id
left join {{ ref('dim_location') }} dz on dz.location_id = c.do_location_id
left join {{ ref('dim_vendor') }} v on v.vendor_id = c.vendor_id
left join {{ ref('dim_payment_type') }} p on p.payment_type_id = c.payment_type
cross join (select payment_type_key from {{ ref('dim_payment_type') }} where payment_type_id = 5) p5
left join {{ ref('dim_rate_code') }} r on r.rate_code_id = c.rate_code_id
cross join (select rate_code_key from {{ ref('dim_rate_code') }} where rate_code_id = 99) r99
left join {{ ref('dim_passenger_group') }} g
    on c.passenger_count between g.min_passengers and g.max_passengers
left join {{ ref('dim_distance_band') }} b
    on c.miles >= b.min_miles and c.miles < coalesce(b.max_miles, 99999999)
left join {{ ref('dim_trip_flag') }} fl
    on fl.store_and_fwd_flag = coalesce(c.store_and_fwd_flag, 'Không xác định')
   and fl.is_adjustment = c.is_adjustment
   and fl.is_valid_for_avg = c.is_valid
