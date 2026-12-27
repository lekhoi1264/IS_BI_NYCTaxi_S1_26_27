"""Xuất Dim, bảng tổng hợp và cube ra Parquet cho Power BI."""
from mage_taxi.utils import config
from mage_taxi.utils.warehouse import connect

# tên file -> câu truy vấn. Fact 79 triệu dòng không xuất: Power BI dùng các bảng tổng hợp.
TABLES = {
    # Bỏ thành viên -1 vì Power BI yêu cầu bảng ngày không có ngày trống
    "dim_date": "SELECT * FROM dds.dim_date WHERE date_key <> -1 ORDER BY date_key",
    "dim_time": "SELECT * FROM dds.dim_time ORDER BY time_key",
    "dim_location": "SELECT * FROM dds.dim_location ORDER BY location_key",
    # Bản sao cho vai trò điểm trả của bảng tuyến đường (role-playing)
    "dim_dropoff_location": """SELECT location_key AS dropoff_location_key, zone_name AS dropoff_zone_name,
        zone_label AS dropoff_zone_label, borough AS dropoff_borough, borough_group AS dropoff_borough_group
        FROM dds.dim_location ORDER BY 1""",
    "dim_vendor": "SELECT * FROM dds.dim_vendor ORDER BY 1",
    "dim_payment_type": "SELECT * FROM dds.dim_payment_type ORDER BY 1",
    "dim_rate_code": "SELECT * FROM dds.dim_rate_code ORDER BY 1",
    "dim_passenger_group": "SELECT * FROM dds.dim_passenger_group ORDER BY 1",
    "dim_distance_band": "SELECT * FROM dds.dim_distance_band ORDER BY 1",
    "agg_trip_daily": "SELECT * FROM olap.agg_trip_daily ORDER BY pickup_date_key, pickup_location_key",
    "agg_pickup_hourly": "SELECT * FROM olap.agg_pickup_hourly ORDER BY pickup_date_key, pickup_time_key",
    "agg_dropoff_hourly": "SELECT * FROM olap.agg_dropoff_hourly ORDER BY dropoff_date_key, dropoff_time_key",
    # Thêm tên tuyến để làm trục biểu đồ. Zone trùng tên (ví dụ Corona) thì ghi kèm mã.
    "agg_route_monthly": """WITH z AS (
            SELECT location_key, if(count(*) OVER (PARTITION BY zone_name) = 1, zone_name, zone_label) AS ten
            FROM dds.dim_location)
        SELECT a.*, pu.ten || ' → ' || dz.ten AS route_name
        FROM olap.agg_route_monthly a
        JOIN z pu ON pu.location_key = a.pickup_location_key
        JOIN z dz ON dz.location_key = a.dropoff_location_key
        ORDER BY month_date_key, pickup_location_key""",
    "agg_trip_segment": "SELECT * FROM olap.agg_trip_segment ORDER BY month_date_key, pickup_location_key",
    "cube_trip": "SELECT * FROM olap.cube_trip",
}


def _cast(name: str, dtype: str) -> str:
    """Đưa số nguyên nhỏ về INTEGER để Power BI nhận đúng kiểu khi nối khóa."""
    return f'CAST("{name}" AS INTEGER) AS "{name}"' if dtype in ("TINYINT", "SMALLINT") else f'"{name}"'


def export_all() -> list:
    results = []
    with connect() as con:
        for name, sql in TABLES.items():
            cols = con.execute(f"DESCRIBE {sql}").fetchall()
            select = ", ".join(_cast(c[0], c[1]) for c in cols)
            final = config.EXPORT_DIR / f"{name}.parquet"
            tmp = final.with_suffix(".tmp")
            con.execute(f"COPY (SELECT {select} FROM ({sql})) TO '{tmp.as_posix()}' "
                        "(FORMAT parquet, COMPRESSION snappy)")
            try:
                tmp.replace(final)  # chỉ thay file cũ khi đã ghi xong
            except PermissionError as e:
                raise RuntimeError(f"Không ghi được {final}. Đóng Power BI rồi chạy lại.") from e
            rows = con.execute(f"SELECT count(*) FROM read_parquet('{final.as_posix()}')").fetchone()[0]
            size = final.stat().st_size / 1e6
            print(f"{name}: {rows:,} dòng, {size:.1f} MB", flush=True)
            results.append({"file": final.name, "rows": rows, "mb": round(size, 1)})
    print("Thư mục:", config.EXPORT_DIR, flush=True)
    return results
