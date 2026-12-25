-- Junk dimension: mọi tổ hợp cờ có thể xảy ra (bản ghi điều chỉnh không bao giờ hợp lệ để tính trung bình)
with flags as (
    select f.store_and_fwd_flag, f.f_order, a.is_adjustment, v.is_valid_for_avg
    from (values ('N', 1), ('Y', 2), ('Không xác định', 3)) f(store_and_fwd_flag, f_order)
    cross join (values (false), (true)) a(is_adjustment)
    cross join (values (true), (false)) v(is_valid_for_avg)
    where not (a.is_adjustment and v.is_valid_for_avg)
)
select
    cast(row_number() over (order by f_order, is_adjustment, is_valid_for_avg desc) as smallint) as trip_flag_key,
    store_and_fwd_flag,
    is_adjustment,
    is_valid_for_avg,
    case when is_adjustment then 'Bản ghi điều chỉnh'
         when is_valid_for_avg then 'Chuyến hợp lệ'
         else 'Chuyến ngoại lai' end
      || ', lưu tạm: ' || store_and_fwd_flag as flag_description
from flags
