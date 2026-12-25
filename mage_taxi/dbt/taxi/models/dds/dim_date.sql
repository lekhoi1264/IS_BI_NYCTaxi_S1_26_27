with days as (
    select cast(d as date) as full_date
    from generate_series(date '{{ var("pickup_from") }}', date '{{ var("dim_date_to") }}', interval 1 day) t(d)
)
select
    cast(strftime(full_date, '%Y%m%d') as integer)            as date_key,
    full_date,
    cast(day(full_date) as tinyint)                           as day_of_month,
    cast(isodow(full_date) as tinyint)                        as day_of_week_no,
    ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ nhật'][isodow(full_date)] as day_of_week_name,
    isodow(full_date) >= 6                                    as is_weekend,
    cast(month(full_date) as tinyint)                         as month_no,
    'Tháng ' || month(full_date)                              as month_name,
    strftime(full_date, '%Y-%m')                              as year_month,
    cast((year(full_date) - 2023) * 12 + month(full_date) as smallint) as month_index,
    cast(quarter(full_date) as tinyint)                       as quarter,
    cast(year(full_date) as smallint)                         as year,
    cast(day(last_day(full_date)) as tinyint)                 as days_in_month,
    h.holiday_date is not null                                as is_holiday,
    h.holiday_name
from days
left join {{ ref('seed_holiday') }} h on h.holiday_date = full_date
union all
select -1, null, null, null, 'Không xác định', null, null, 'Không xác định', null, null, null, null, null, null, null
