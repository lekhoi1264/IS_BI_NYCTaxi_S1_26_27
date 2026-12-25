-- OLAP cube: ROLLUP(năm -> quý -> tháng -> ngày) x CUBE(borough, vendor, hình thức thanh toán, khung giờ).
-- Mức đã gộp mang nhãn 'ALL'. Dùng GROUPING() để phân biệt với giá trị trống thật.
-- Khi truy vấn phải chọn đúng một mức cho MỌI chiều, nếu không sẽ cộng trùng.
with base as (
    select
        d.year, d.quarter, d.year_month, d.full_date,
        l.borough_group, v.vendor_group, p.payment_group, t.time_period,
        sum(f.trip_count) as trip_count,
        sum(f.passenger_count) as passenger_count,
        sum(f.total_amount) as total_amount,
        sum(f.valid_trip_count) as valid_trip_count,
        sum(f.valid_distance) as valid_distance,
        sum(f.valid_duration_min) as valid_duration_min
    from {{ ref('fact_trip') }} f
    join {{ ref('dim_date') }} d on d.date_key = f.pickup_date_key
    join {{ ref('dim_time') }} t on t.time_key = f.pickup_time_key
    join {{ ref('dim_location') }} l on l.location_key = f.pickup_location_key
    join {{ ref('dim_vendor') }} v on v.vendor_key = f.vendor_key
    join {{ ref('dim_payment_type') }} p on p.payment_type_key = f.payment_type_key
    group by all
)
select
    case grouping_id(year, quarter, year_month, full_date)
        when 0 then 'Day' when 1 then 'Month' when 3 then 'Quarter' when 7 then 'Year' else 'All' end as date_level,
    if(grouping(year) = 1, 'ALL', cast(year as varchar))                    as year,
    if(grouping(quarter) = 1, 'ALL', 'Q' || quarter)                        as quarter,
    if(grouping(year_month) = 1, 'ALL', year_month)                         as year_month,
    full_date,
    if(grouping(borough_group) = 1, 'ALL', borough_group)                   as borough,
    if(grouping(vendor_group) = 1, 'ALL', vendor_group)                     as vendor,
    if(grouping(payment_group) = 1, 'ALL', payment_group)                   as payment,
    if(grouping(time_period) = 1, 'ALL', time_period)                       as time_period,
    cast(grouping_id(borough_group, vendor_group, payment_group, time_period) as integer) as group_id,
    {{ sum_measures(['trip_count', 'passenger_count', 'total_amount', 'valid_trip_count', 'valid_distance', 'valid_duration_min']) }}
from base
group by rollup (year, quarter, year_month, full_date), cube (borough_group, vendor_group, payment_group, time_period)
