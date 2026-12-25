-- Mỗi ô của cube chỉ xuất hiện một lần
select date_level, year, quarter, year_month, full_date, borough, vendor, payment, time_period
from {{ ref('cube_trip') }}
group by all
having count(*) > 1
