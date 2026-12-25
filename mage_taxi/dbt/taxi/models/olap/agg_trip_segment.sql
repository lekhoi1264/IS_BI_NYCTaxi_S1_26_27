-- Tháng đón x zone đón x vendor x thanh toán x biểu giá x nhóm khách x nhóm quãng đường. Phục vụ Q5, Q10, Q11
select
    {{ month_key('pickup_date_key') }} as month_date_key, pickup_location_key, vendor_key, payment_type_key,
    rate_code_key, passenger_group_key, distance_band_key,
    {{ all_measures() }}
from {{ ref('fact_trip') }}
group by all
