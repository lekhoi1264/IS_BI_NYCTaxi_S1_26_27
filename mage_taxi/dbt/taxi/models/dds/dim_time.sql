-- Khung giờ theo QU9
select
    cast(h as tinyint)                                         as time_key,
    cast(h as tinyint)                                         as hour_of_day,
    printf('%02d:00-%02d:59', h, h)                            as hour_label,
    case when h < 6 then 'Đêm khuya' when h < 10 then 'Sáng' when h < 16 then 'Giữa ngày'
         when h < 20 then 'Chiều tối' else 'Tối' end           as time_period,
    cast(case when h < 6 then 1 when h < 10 then 2 when h < 16 then 3
              when h < 20 then 4 else 5 end as tinyint)        as time_period_order
from range(24) t(h)
