-- Tháng đón x zone đón x zone trả. Phục vụ Q7
select
    {{ month_key('pickup_date_key') }} as month_date_key, pickup_location_key, dropoff_location_key,
    {{ sum_measures(['trip_count', 'total_amount', 'valid_trip_count', 'valid_distance', 'valid_duration_min']) }}
from {{ ref('fact_trip') }}
group by all
