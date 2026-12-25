-- Ở mỗi mức tổng hợp của cube, cộng tất cả các ô phải ra đúng tổng của Fact
with fact as (
    select sum(trip_count) as trips, sum(total_amount) as amount from {{ ref('fact_trip') }}
)
select c.date_level, c.group_id, sum(c.trip_count) as trips, sum(c.total_amount) as amount
from {{ ref('cube_trip') }} c
group by all
having sum(c.trip_count) <> (select trips from fact) or sum(c.total_amount) <> (select amount from fact)
