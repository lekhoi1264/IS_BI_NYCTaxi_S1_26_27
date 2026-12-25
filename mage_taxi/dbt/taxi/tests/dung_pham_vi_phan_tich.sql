-- QU12: ngày đón trong 2023-2024, không trả trước khi đón, quãng đường không âm
select trip_key from {{ ref('fact_trip') }}
where pickup_datetime < timestamp '{{ var("pickup_from") }}'
   or pickup_datetime >= timestamp '{{ var("pickup_to") }}'
   or dropoff_datetime < pickup_datetime
   or trip_distance < 0
