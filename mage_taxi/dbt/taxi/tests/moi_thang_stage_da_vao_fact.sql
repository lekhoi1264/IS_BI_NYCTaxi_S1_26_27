-- depends_on: {{ ref('fact_trip') }}
-- Sau khi nạp Fact, không còn tháng nào chờ nạp
select * from {{ ref('months_to_load') }}
