-- Cước + phụ phí + thuế + tip + phần chênh lệch = total_amount, trên từng dòng
select trip_key from {{ ref('fact_trip') }}
where fare_amount + extra + mta_tax + tip_amount + tolls_amount + improvement_surcharge
      + coalesce(congestion_surcharge, 0) + coalesce(airport_fee, 0) + other_amount <> total_amount
