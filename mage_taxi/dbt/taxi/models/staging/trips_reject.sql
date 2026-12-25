{{ config(materialized='incremental', incremental_strategy='append',
          pre_hook="{% if is_incremental() %}delete from {{ this }} where source_file in (select source_file from {{ ref('months_to_load') }}){% endif %}") }}
-- depends_on: {{ ref('months_to_load') }}
-- Các dòng không được vào Fact, kèm lý do (QU12 và mục 3.5):
--   E01 thời điểm đón ngoài phạm vi 2023-2024
--   E02 thời điểm trả sớm hơn thời điểm đón
--   E03 quãng đường âm
--   D01 trùng hoàn toàn với một dòng khác trong cùng file (giữ lại dòng đầu)
with src as not materialized (
    select * from {{ source('stage', 'trips_raw') }}
    where {{ only_new_months() }}
),

errors as (
    select *,
        case
            when pickup_datetime < timestamp '{{ var("pickup_from") }}'
              or pickup_datetime >= timestamp '{{ var("pickup_to") }}' then 'E01'
            when dropoff_datetime < pickup_datetime then 'E02'
            when trip_distance < 0 then 'E03'
        end as reject_code
    from src
),

-- Tìm nhanh nhóm nghi trùng bằng hàm băm, sau đó so lại đủ 19 cột
suspects as (
    select hash(source_file, {{ trip_columns() }}) as row_hash
    from src
    group by 1
    having count(*) > 1
),

duplicates as (
    select s.source_file, s.source_row,
        row_number() over (partition by s.source_file, {{ trip_columns() }} order by s.source_row) as rn
    from src s
    join suspects x
      on x.row_hash = hash(s.source_file, {{ trip_columns() }})
)

select
    e.* exclude (reject_code),
    coalesce(e.reject_code, 'D01') as reject_code,
    case coalesce(e.reject_code, 'D01')
        when 'E01' then 'Thời điểm đón ngoài phạm vi phân tích'
        when 'E02' then 'Thời điểm trả sớm hơn thời điểm đón'
        when 'E03' then 'Quãng đường âm'
        when 'D01' then 'Trùng hoàn toàn với dòng khác'
    end as reject_reason
from errors e
left join duplicates d
  on d.source_file = e.source_file and d.source_row = e.source_row and d.rn > 1
where e.reject_code is not null or d.source_row is not null
