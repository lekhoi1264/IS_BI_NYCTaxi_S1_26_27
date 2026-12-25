-- Các tháng có dữ liệu Stage mới hơn dữ liệu đã nạp vào DDS (nạp tăng dần).
-- So LSET của lần nạp Stage hiện tại với LSET đã dùng khi nạp Fact.
select
    right(m.source_name, 7) as source_file,
    m.lset
from {{ source('etl', 'metadata') }} m
left join {{ source('etl', 'dds_load') }} d
    on d.source_file = right(m.source_name, 7)
where m.source_name like 'yellow_%'
  and m.lset is not null
  and m.lset is distinct from d.lset
