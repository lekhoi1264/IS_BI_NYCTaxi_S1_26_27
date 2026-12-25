-- Stage = Fact + Reject ở mọi tháng, cả số dòng lẫn tổng tiền
select * from {{ ref('dds_reconciliation') }} where not ok
