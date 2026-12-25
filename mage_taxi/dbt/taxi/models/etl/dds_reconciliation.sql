-- Đối soát từng tháng: Stage = Fact + Reject, cả số dòng lẫn tổng tiền
with stg as (
    select source_file, count(*) as stage_rows, sum(cast(total_amount as decimal(10,2))) as stage_amount
    from {{ source('stage', 'trips_raw') }} group by 1
),
rej as (
    select source_file, count(*) as reject_rows, sum(cast(total_amount as decimal(10,2))) as reject_amount
    from {{ ref('trips_reject') }} group by 1
),
fct as (
    select source_file, count(*) as fact_rows, sum(total_amount) as fact_amount,
           sum(trip_count) as trips
    from {{ ref('fact_trip') }} group by 1
)
select
    source_file,
    coalesce(stage_rows, 0) as stage_rows,
    coalesce(reject_rows, 0) as reject_rows,
    coalesce(fact_rows, 0) as fact_rows,
    coalesce(trips, 0) as trips,
    coalesce(stage_amount, 0) as stage_amount,
    coalesce(reject_amount, 0) as reject_amount,
    coalesce(fact_amount, 0) as fact_amount,
    coalesce(stage_rows, 0) = coalesce(reject_rows, 0) + coalesce(fact_rows, 0)
        and coalesce(stage_amount, 0) = coalesce(reject_amount, 0) + coalesce(fact_amount, 0) as ok
from stg
full join rej using (source_file)
full join fct using (source_file)
