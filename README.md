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
| `python run.py dds` | Nạp Stage → DDS và kiểm thử, chỉ xử lý các tháng mới |
| `python run.py dds --full-refresh` | Dựng lại toàn bộ Fact, cần khi đổi luật hoặc đổi file trong `seeds/` |
| `python run.py olap` | Dựng bảng tổng hợp, cube và xuất Parquet cho Power BI |
| `python run.py dbt test` | Chạy riêng kiểm thử dbt |
| `python run.py status` | Xem trạng thái nạp từng nguồn |

**Chạy tự động:** pipeline `p00_tu_dong` chạy lần lượt `p01_nap_stage`, `p02_nap_dds`, `p03_olap`; một bước lỗi thì các bước sau không chạy.
Lịch nằm trong `mage_taxi/pipelines/p00_tu_dong/triggers.yaml`: 09:00 ngày 5 hằng tháng (giờ Việt Nam), vì TLC công bố dữ liệu mỗi tháng một lần.
Mage phải đang mở thì lịch mới chạy. Nếu lỡ giờ, Mage chạy bù khi mở lại. Sau khi chạy xong, mở Power BI và bấm **Refresh**.

**Chạy tay:** trong Mage, chạy lần lượt `p01_nap_stage`, `p02_nap_dds` rồi `p03_olap`. Pipeline `p01_nap_stage` có hai biến: `months` (`2023-01`, `2023-01,2023-02` hoặc `all`)
và `force` (`true` để nạp lại dù file không đổi).

## Cấu trúc

```
run.py                     lệnh chạy chung
.env.example               cấu hình mẫu
data/ref/                  Taxi Zone Lookup, Shapefile, Data Dictionary
powerbi/                   mô hình dữ liệu và 6 trang báo cáo (định dạng PBIP)
mage_taxi/
  utils/                   cấu hình, khởi tạo kho, nạp stage
  data_loaders/, custom/, data_exporters/   các khối của pipeline
  pipelines/               p00_tu_dong: chạy p01 -> p02 -> p03 theo lịch;
                           p01_nap_stage: Source -> Stage; p02_nap_dds: Stage -> DDS;
                           p03_olap: DDS -> OLAP và xuất Parquet cho Power BI
  dbts/                    lệnh chọn model của các khối dbt
  dbt/taxi/
    seeds/                 danh mục Vendor, Payment, Rate code, nhóm khách, nhóm quãng đường, ngày lễ
    models/staging/        months_to_load (tháng cần nạp), trips_reject (dòng bị loại)
    models/dds/            9 Dim và fact_trip
    models/olap/           5 bảng tổng hợp và cube_trip
    models/etl/            dds_reconciliation (đối soát Stage = Fact + Reject)
    tests/                 kiểm thử nghiệp vụ
```

## Power BI

1. Chạy `p03_olap` (hoặc `python run.py olap`) để có file Parquet trong `C:/bi_taxi/export`.
2. Mở `powerbi/NYC_Taxi_BI.pbip` bằng Power BI Desktop, bấm **Refresh**.
3. Kho đặt ở chỗ khác: **Transform data → Edit parameters**, sửa `ThuMucParquet`.

Bản đồ zone: `powerbi/nyc_taxi_zones.topo.json` (tạo từ Taxi Zones Shapefile, đổi sang WGS84).

## Các schema trong kho

| Schema | Nội dung |
|---|---|
| `etl` | `metadata` (trạng thái, LSET, CET từng nguồn), `load_log` (lịch sử nạp), `dds_load` (tháng đã vào Fact), `dds_reconciliation` (đối soát) |
| `stage` | `trips_raw`, `zone_lookup`, `zone_shape`, `trips_reject`, các bảng `seed_*` |
| `dds` | `fact_trip` và 9 bảng `dim_*` |
| `olap` | `agg_trip_daily`, `agg_pickup_hourly`, `agg_dropoff_hourly`, `agg_route_monthly`, `agg_trip_segment`, `cube_trip` |

Truy vấn trả lời Q1–Q14 và 5 phép OLAP: `notebooks/OLAP_Queries.ipynb`.
File Parquet cho Power BI nằm trong `BI_HOME/export` (mặc định `C:/bi_taxi/export`), không push lên GitHub.
