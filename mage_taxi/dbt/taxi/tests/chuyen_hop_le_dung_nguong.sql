-- QU10: chuyến hợp lệ phải trong ngưỡng và measure valid_* phải khớp với cờ
select f.trip_key
from {{ ref('fact_trip') }} f
join {{ ref('dim_trip_flag') }} d using (trip_flag_key)
where d.is_valid_for_avg <> (f.valid_trip_count = 1)
   or (f.valid_trip_count = 0 and (f.valid_distance <> 0 or f.valid_duration_min <> 0))
   or (f.valid_trip_count = 1 and (
          f.trip_count = 0
          or f.valid_distance <> f.trip_distance
          or f.trip_distance <= 0 or f.trip_distance > {{ var('max_valid_miles') }}
          or f.dropoff_datetime <= f.pickup_datetime
          or f.dropoff_datetime > f.pickup_datetime + interval {{ var('max_valid_hours') }} hour))
