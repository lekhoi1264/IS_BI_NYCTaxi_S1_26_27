-- SCD Type 1. Khóa đánh số theo location_id nên không đổi khi nạp lại hoặc khi TLC thêm zone mới ở cuối.
select
    cast(row_number() over (order by l.location_id) as smallint) as location_key,
    cast(l.location_id as smallint)                              as location_id,
    l.zone                                                       as zone_name,
    l.zone || ' (' || l.location_id || ')'                       as zone_label,
    l.borough,
    case when l.borough in ('Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island')
         then l.borough else 'Khác' end                          as borough_group,
    l.service_zone,
    s.location_id is not null                                    as has_geometry,
    cast(s.centroid_lat as decimal(9,6))                         as centroid_lat,
    cast(s.centroid_lon as decimal(9,6))                         as centroid_lon
from {{ source('stage', 'zone_lookup') }} l
left join {{ source('stage', 'zone_shape') }} s using (location_id)
union all
select -1, null, 'Không xác định', 'Không xác định', 'Không xác định', 'Khác', null, false, null, null
