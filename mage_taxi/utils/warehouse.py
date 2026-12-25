"""Kết nối và khởi tạo kho DuckDB (schema, bảng metadata, bảng stage)."""
from contextlib import contextmanager

import duckdb

from mage_taxi.utils import config

DDL = """
CREATE SCHEMA IF NOT EXISTS etl;    -- metadata và nhật ký nạp
CREATE SCHEMA IF NOT EXISTS stage;  -- dữ liệu nguồn, giữ nguyên giá trị
CREATE SCHEMA IF NOT EXISTS dds;    -- Fact và Dim
CREATE SCHEMA IF NOT EXISTS olap;   -- cube và bảng tổng hợp

-- Mỗi nguồn (mỗi file tháng) một dòng: trạng thái mới nhất
CREATE TABLE IF NOT EXISTS etl.metadata (
    source_name  VARCHAR PRIMARY KEY,  -- ví dụ yellow_2023-01, zone_lookup
    file_name    VARCHAR NOT NULL,
    file_size    BIGINT,
    file_mtime   TIMESTAMP,
    lset         TIMESTAMP,            -- Last Successful Extraction Time
    cet          TIMESTAMP,            -- Current Extraction Time
    status       VARCHAR NOT NULL,     -- RUNNING / SUCCESS / FAILED
    source_rows  BIGINT,
    loaded_rows  BIGINT,
    message      VARCHAR
);

-- Mỗi lần nạp một dòng: lịch sử đầy đủ
CREATE TABLE IF NOT EXISTS etl.load_log (
    source_name  VARCHAR,
    started_at   TIMESTAMP,
    finished_at  TIMESTAMP,
    status       VARCHAR,              -- SUCCESS / FAILED / SKIPPED
    loaded_rows  BIGINT,
    message      VARCHAR
);

-- Tháng nào đã vào Fact, theo phiên bản Stage nào (dùng cho nạp tăng dần Stage -> DDS)
CREATE TABLE IF NOT EXISTS etl.dds_load (
    source_file  VARCHAR PRIMARY KEY,
    lset         TIMESTAMP             -- LSET của Stage tại lần nạp Fact gần nhất
);

CREATE TABLE IF NOT EXISTS stage.trips_raw (
    source_file            VARCHAR NOT NULL,  -- tháng của file nguồn, ví dụ 2023-01
    source_row             BIGINT  NOT NULL,  -- vị trí dòng trong file, dùng để truy vết
    vendor_id              INTEGER,
    pickup_datetime        TIMESTAMP,
    dropoff_datetime       TIMESTAMP,
    passenger_count        INTEGER,
    trip_distance          DOUBLE,
    rate_code_id           INTEGER,
    store_and_fwd_flag     VARCHAR,
    pu_location_id         INTEGER,
    do_location_id         INTEGER,
    payment_type           INTEGER,
    fare_amount            DOUBLE,
    extra                  DOUBLE,
    mta_tax                DOUBLE,
    tip_amount             DOUBLE,
    tolls_amount           DOUBLE,
    improvement_surcharge  DOUBLE,
    total_amount           DOUBLE,
    congestion_surcharge   DOUBLE,
    airport_fee            DOUBLE
);

CREATE TABLE IF NOT EXISTS stage.zone_lookup (
    location_id   INTEGER,
    borough       VARCHAR,
    zone          VARCHAR,
    service_zone  VARCHAR
);

CREATE TABLE IF NOT EXISTS stage.zone_shape (
    location_id   INTEGER,
    borough       VARCHAR,
    zone          VARCHAR,
    centroid_lat  DOUBLE,
    centroid_lon  DOUBLE
);
"""


@contextmanager
def connect(read_only: bool = False):
    """Mở kho rồi luôn đóng lại, vì DuckDB chỉ cho một tiến trình ghi tại một thời điểm."""
    config.make_dirs()
    try:
        con = duckdb.connect(str(config.WAREHOUSE), read_only=read_only)
    except duckdb.IOException as e:
        raise RuntimeError(
            f"Không mở được kho {config.WAREHOUSE}. Nếu báo 'lock' hoặc 'being used by another "
            f"process': đóng notebook, Power BI hoặc cửa sổ khác đang mở kho rồi chạy lại.\n{e}"
        ) from e
    try:
        con.execute(f"SET memory_limit = '{config.MEMORY_LIMIT}'")
        con.execute(f"SET temp_directory = '{config.TMP_DIR.as_posix()}'")
        con.execute("SET preserve_insertion_order = false")
        yield con
    finally:
        con.close()


def init_warehouse() -> str:
    with connect() as con:
        con.execute(DDL)
    return str(config.WAREHOUSE)
