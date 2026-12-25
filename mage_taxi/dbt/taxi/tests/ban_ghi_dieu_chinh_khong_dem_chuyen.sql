-- QU2: total_amount < 0 khi và chỉ khi trip_count = 0; bản ghi điều chỉnh không có số khách
select trip_key from {{ ref('fact_trip') }}
where (total_amount < 0) <> (trip_count = 0)
   or (trip_count = 0 and passenger_count is not null)
