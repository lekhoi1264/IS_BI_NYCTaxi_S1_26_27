-- QU7: số khách chỉ từ 1 đến 6 và khớp với nhóm hành khách
select f.trip_key
from {{ ref('fact_trip') }} f
join {{ ref('dim_passenger_group') }} g using (passenger_group_key)
where f.passenger_count is not null
  and (g.min_passengers is null or f.passenger_count not between g.min_passengers and g.max_passengers)
