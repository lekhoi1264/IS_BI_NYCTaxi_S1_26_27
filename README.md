# Hệ thống BI cho dữ liệu NYC Yellow Taxi 2023–2024

Đồ án CSC12107 – Hệ thống thông tin phục vụ trí tuệ kinh doanh, nhóm 07.

Công cụ: DuckDB (kho), dbt (biến đổi, kiểm thử), Mage (điều phối), Power BI (dashboard).
Quy trình ETL được cài đặt theo hướng ELT: nạp dữ liệu nguồn vào Stage trước, sau đó biến đổi bằng dbt trong DuckDB.

## Cài đặt (Windows, làm một lần)

```powershell
pymanager install 3.11
pymanager exec -V:3.11 -m venv C:\venvs\bi
C:\venvs\bi\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
```

Mở `.env` và sửa `BI_HOME` nếu muốn đặt kho ở chỗ khác `C:/bi_taxi` (cần khoảng 10 GB trống).

**Dữ liệu:** tải 24 file `yellow_tripdata_2023-01.parquet` … `yellow_tripdata_2024-12.parquet` từ
[trang TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) vào `data/raw/`.

## Chạy

Kích hoạt môi trường trước: `C:\venvs\bi\Scripts\Activate.ps1`

| Lệnh | Việc |
|---|---|
| `python run.py mage` | Mở Mage tại http://localhost:6789 |
| `python run.py stage --months 2023-01` | Nạp stage không qua Mage; dùng `all` cho cả 24 tháng |
| `python run.py dbt test` | Chạy kiểm thử dbt |
| `python run.py status` | Xem trạng thái nạp từng nguồn |

Trong Mage, pipeline `p01_nap_stage` có hai biến: `months` (`2023-01`, `2023-01,2023-02` hoặc `all`)
và `force` (`true` để nạp lại dù file không đổi).

## Cấu trúc

```
run.py                     lệnh chạy chung
.env.example               cấu hình mẫu
data/ref/                  Taxi Zone Lookup, Shapefile, Data Dictionary
mage_taxi/
  utils/                   cấu hình, khởi tạo kho, nạp stage
  data_loaders/, custom/   các khối của pipeline
  pipelines/               p01_nap_stage: Source -> Stage
  dbt/taxi/                model và test dbt
```

## Các schema trong kho

| Schema | Nội dung |
|---|---|
| `etl` | `metadata` (trạng thái, LSET, CET từng nguồn), `load_log` (lịch sử nạp) |
| `stage` | `trips_raw`, `zone_lookup`, `zone_shape` |
| `dds` | Fact và Dim |
| `olap` | Cube và bảng tổng hợp |

## Lỗi thường gặp

- **Không mở được kho / being used by another process:** DuckDB chỉ cho một chương trình ghi.
  Đóng notebook, Power BI hoặc cửa sổ khác đang mở `warehouse.duckdb`.
- **Đang dùng Python khác 3.11:** chưa kích hoạt môi trường.
- Không mở kho bằng phiên bản DuckDB khác 1.5.5.
