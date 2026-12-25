-- Ngày đón x giờ đón x zone đón x vendor. Phục vụ Q2, Q4 (lượt đón), Q13 (lượt đón), Q14
select
    pickup_date_key, pickup_time_key, pickup_location_key, vendor_key,
    {{ sum_measures(['trip_count', 'total_amount', 'valid_trip_count', 'valid_distance', 'valid_duration_min']) }}
from {{ ref('fact_trip') }}
group by all
