-- Ngày trả x giờ trả x zone trả. Phục vụ Q4 (lượt trả), Q13 (lượt trả)
select
    dropoff_date_key, dropoff_time_key, dropoff_location_key,
    {{ sum_measures(['trip_count']) }}
from {{ ref('fact_trip') }}
group by all
