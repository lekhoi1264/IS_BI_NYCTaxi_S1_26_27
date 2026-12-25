-- Ngày đón x zone đón x vendor x thanh toán x biểu giá (mục 5.4.3). Phục vụ Q1, Q3, Q6, Q8, Q9, Q10, Q12
select
    pickup_date_key, pickup_location_key, vendor_key, payment_type_key, rate_code_key,
    {{ all_measures() }}
from {{ ref('fact_trip') }}
group by all
