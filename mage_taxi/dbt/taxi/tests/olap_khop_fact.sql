-- Mọi bảng tổng hợp phải có cùng số chuyến và doanh thu với Fact
with fact as (
    select sum(trip_count) as trips, sum(total_amount) as amount from {{ ref('fact_trip') }}
),
agg as (
    select 'agg_trip_daily' as tbl, sum(trip_count) as trips, sum(total_amount) as amount from {{ ref('agg_trip_daily') }}
    union all select 'agg_pickup_hourly', sum(trip_count), sum(total_amount) from {{ ref('agg_pickup_hourly') }}
    union all select 'agg_dropoff_hourly', sum(trip_count), null from {{ ref('agg_dropoff_hourly') }}
    union all select 'agg_route_monthly', sum(trip_count), sum(total_amount) from {{ ref('agg_route_monthly') }}
    union all select 'agg_trip_segment', sum(trip_count), sum(total_amount) from {{ ref('agg_trip_segment') }}
)
select * from agg cross join fact
where agg.trips <> fact.trips or agg.amount <> fact.amount
