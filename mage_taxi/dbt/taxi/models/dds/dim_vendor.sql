-- SCD Type 1: đổi tên vendor thì sửa seed_vendor.csv, khóa giữ nguyên
select * from {{ ref('seed_vendor') }}
