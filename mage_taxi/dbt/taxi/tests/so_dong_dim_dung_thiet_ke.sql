-- Số dòng của từng Dim theo thiết kế ở mục 5.2.2 của báo cáo
select * from (
    select 'dim_date' as dim, count(*) as n, 763 as expected from {{ ref('dim_date') }}
    union all select 'dim_time', count(*), 24 from {{ ref('dim_time') }}
    union all select 'dim_location', count(*), 266 from {{ ref('dim_location') }}
    union all select 'dim_vendor', count(*), 5 from {{ ref('dim_vendor') }}
    union all select 'dim_payment_type', count(*), 7 from {{ ref('dim_payment_type') }}
    union all select 'dim_rate_code', count(*), 7 from {{ ref('dim_rate_code') }}
    union all select 'dim_passenger_group', count(*), 4 from {{ ref('dim_passenger_group') }}
    union all select 'dim_distance_band', count(*), 7 from {{ ref('dim_distance_band') }}
    union all select 'dim_trip_flag', count(*), 9 from {{ ref('dim_trip_flag') }}
) where n <> expected
