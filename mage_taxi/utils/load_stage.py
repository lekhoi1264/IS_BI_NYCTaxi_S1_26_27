"""Source -> Stage: nạp dữ liệu nguồn vào kho, chỉ thống nhất tên cột và kiểu dữ liệu.

Không làm sạch ở đây. Mọi luật nghiệp vụ được thực hiện sau bằng dbt (hướng ELT).
"""
import re
from datetime import datetime
from pathlib import Path

from mage_taxi.utils import config
from mage_taxi.utils.warehouse import connect

FILE_RE = re.compile(r"yellow_tripdata_(\d{4}-\d{2})\.parquet$")
VALID_YEARS = ("2023", "2024")

# cột stage -> (cột nguồn, kiểu). DuckDB so khớp tên cột không phân biệt hoa/thường,
# nên airport_fee (file 01/2023) và Airport_fee (23 file còn lại) vào cùng một cột.
COLUMNS = {
    "vendor_id": ("VendorID", "INTEGER"),
    "pickup_datetime": ("tpep_pickup_datetime", "TIMESTAMP"),
    "dropoff_datetime": ("tpep_dropoff_datetime", "TIMESTAMP"),
    "passenger_count": ("passenger_count", "INTEGER"),
    "trip_distance": ("trip_distance", "DOUBLE"),
    "rate_code_id": ("RatecodeID", "INTEGER"),
    "store_and_fwd_flag": ("store_and_fwd_flag", "VARCHAR"),
    "pu_location_id": ("PULocationID", "INTEGER"),
    "do_location_id": ("DOLocationID", "INTEGER"),
    "payment_type": ("payment_type", "INTEGER"),
    "fare_amount": ("fare_amount", "DOUBLE"),
    "extra": ("extra", "DOUBLE"),
    "mta_tax": ("mta_tax", "DOUBLE"),
    "tip_amount": ("tip_amount", "DOUBLE"),
    "tolls_amount": ("tolls_amount", "DOUBLE"),
    "improvement_surcharge": ("improvement_surcharge", "DOUBLE"),
    "total_amount": ("total_amount", "DOUBLE"),
    "congestion_surcharge": ("congestion_surcharge", "DOUBLE"),
    "airport_fee": ("Airport_fee", "DOUBLE"),
}


# ---------------------------------------------------------------- metadata
def _needs_load(con, name: str, size: int, mtime: datetime, force: bool) -> bool:
    row = con.execute(
        "SELECT lset, status, file_size FROM etl.metadata WHERE source_name = ?", [name]
    ).fetchone()
    if force or row is None:
        return True
    lset, status, old_size = row
    return lset is None or status != "SUCCESS" or old_size != size or mtime > lset


def _run_load(con, name: str, path: Path, force: bool, load_fn) -> dict:
    """Nạp một nguồn trong một transaction và ghi metadata. load_fn trả về (source_rows, loaded_rows)."""
    if not path.exists():
        raise FileNotFoundError(f"Thiếu file nguồn: {path}")
    stat = path.stat()
    mtime = datetime.fromtimestamp(stat.st_mtime).replace(microsecond=0)
    cet = datetime.now().replace(microsecond=0)

    if not _needs_load(con, name, stat.st_size, mtime, force):
        rows = con.execute(
            "SELECT loaded_rows FROM etl.metadata WHERE source_name = ?", [name]
        ).fetchone()[0]
        con.execute(
            "INSERT INTO etl.load_log VALUES (?, ?, ?, 'SKIPPED', 0, 'Nguồn không đổi từ lần nạp trước')",
            [name, cet, datetime.now()],
        )
        return {"source_name": name, "status": "SKIPPED", "rows": rows}

    con.execute(
        """INSERT INTO etl.metadata (source_name, file_name, file_size, file_mtime, cet, status)
           VALUES (?, ?, ?, ?, ?, 'RUNNING')
           ON CONFLICT (source_name) DO UPDATE SET file_name = excluded.file_name,
               file_size = excluded.file_size, file_mtime = excluded.file_mtime,
               cet = excluded.cet, status = 'RUNNING', message = NULL""",
        [name, path.name, stat.st_size, mtime, cet],
    )
    try:
        con.execute("BEGIN")
        source_rows, loaded_rows = load_fn(con, path)
        if source_rows != loaded_rows:
            raise ValueError(f"Lệch số dòng: nguồn {source_rows}, stage {loaded_rows}")
        con.execute("COMMIT")
    except Exception as e:
        con.execute("ROLLBACK")
        con.execute(
            "UPDATE etl.metadata SET status = 'FAILED', message = ? WHERE source_name = ?",
            [str(e)[:500], name],
        )
        con.execute(
            "INSERT INTO etl.load_log VALUES (?, ?, ?, 'FAILED', 0, ?)",
            [name, cet, datetime.now(), str(e)[:500]],
        )
        raise
    con.execute(
        """UPDATE etl.metadata SET status = 'SUCCESS', lset = cet,
               source_rows = ?, loaded_rows = ? WHERE source_name = ?""",
        [source_rows, loaded_rows, name],
    )
    con.execute(
        "INSERT INTO etl.load_log VALUES (?, ?, ?, 'SUCCESS', ?, NULL)",
        [name, cet, datetime.now(), loaded_rows],
    )
    return {"source_name": name, "status": "SUCCESS", "rows": loaded_rows}


# ---------------------------------------------------------------- trips
def resolve_months(months: str) -> list:
    """'all' -> mọi file 2023-2024 trong thư mục raw; '2023-01,2023-02' -> đúng các tháng đó."""
    months = str(months).strip()
    if months.lower() == "all":
        found = [m.group(1) for f in config.RAW_DIR.glob("*.parquet") if (m := FILE_RE.search(f.name))]
        result = sorted(m for m in found if m[:4] in VALID_YEARS)
        if not result:
            raise FileNotFoundError(f"Không có file yellow_tripdata_*.parquet trong {config.RAW_DIR}")
        return result
    result = [m.strip() for m in months.split(",") if m.strip()]
    for m in result:
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", m) or m[:4] not in VALID_YEARS:
            raise ValueError(f"Tháng không hợp lệ: '{m}'. Viết dạng 2023-01, trong khoảng 2023-2024.")
    return result


def _load_trip_file(month: str):
    def load(con, path: Path):
        src = path.as_posix().replace("'", "''")
        actual = {r[0].lower() for r in con.execute(
            f"DESCRIBE SELECT * FROM read_parquet('{src}')").fetchall()}
        missing = [c for c, _ in COLUMNS.values() if c.lower() not in actual]
        if missing:
            raise ValueError(f"{path.name} thiếu cột: {missing}")

        select = ",\n".join(f'CAST("{s}" AS {t}) AS {c}' for c, (s, t) in COLUMNS.items())
        con.execute("DELETE FROM stage.trips_raw WHERE source_file = ?", [month])
        con.execute(f"""
            INSERT INTO stage.trips_raw BY NAME
            SELECT '{month}' AS source_file, file_row_number AS source_row, {select}
            FROM read_parquet('{src}', file_row_number = true)""")
        source_rows = con.execute(
            f"SELECT num_rows FROM parquet_file_metadata('{src}')").fetchone()[0]
        loaded = con.execute(
            "SELECT count(*) FROM stage.trips_raw WHERE source_file = ?", [month]).fetchone()[0]
        return source_rows, loaded
    return load


def load_trips(months: str = "2023-01", force: bool = False) -> list:
    results = []
    with connect() as con:
        for month in resolve_months(months):
            path = config.RAW_DIR / f"yellow_tripdata_{month}.parquet"
            r = _run_load(con, f"yellow_{month}", path, force, _load_trip_file(month))
            print(f"{r['source_name']}: {r['status']}, {r['rows']:,} dòng", flush=True)
            results.append(r)
    return results


# ---------------------------------------------------------------- zones
def _load_lookup(con, path: Path):
    src = path.as_posix().replace("'", "''")
    con.execute("DELETE FROM stage.zone_lookup")
    # all_varchar: giữ nguyên chữ "N/A" của zone 264, 265 thay vì biến thành NULL
    con.execute(f"""
        INSERT INTO stage.zone_lookup
        SELECT CAST(LocationID AS INTEGER), Borough, Zone, service_zone
        FROM read_csv('{src}', header = true, all_varchar = true)""")
    with open(path, encoding="utf-8-sig") as f:
        source_rows = sum(1 for line in f if line.strip()) - 1
    return source_rows, con.execute("SELECT count(*) FROM stage.zone_lookup").fetchone()[0]


def _load_shape(con, path: Path):
    import shapefile  # pyshp
    from pyproj import Transformer
    from shapely.geometry import shape

    to_wgs84 = Transformer.from_crs("EPSG:2263", "EPSG:4326", always_xy=True)
    rows = []
    with shapefile.Reader(str(path)) as reader:
        total = len(reader)
        for rec in reader.iterShapeRecords():
            attrs = {k.lower(): v for k, v in rec.record.as_dict().items()}
            c = shape(rec.shape.__geo_interface__).centroid
            lon, lat = to_wgs84.transform(c.x, c.y)
            rows.append([int(attrs["locationid"]), attrs["borough"], attrs["zone"],
                         round(lat, 6), round(lon, 6)])
    con.execute("DELETE FROM stage.zone_shape")
    con.executemany("INSERT INTO stage.zone_shape VALUES (?, ?, ?, ?, ?)", rows)
    return total, con.execute("SELECT count(*) FROM stage.zone_shape").fetchone()[0]


def load_zones(force: bool = False) -> list:
    shp = next(iter(sorted((config.REF_DIR / "taxi_zones").rglob("taxi_zones.shp"))), None)
    if shp is None:
        raise FileNotFoundError(f"Không thấy taxi_zones.shp trong {config.REF_DIR / 'taxi_zones'}")
    with connect() as con:
        results = [
            _run_load(con, "zone_lookup", config.REF_DIR / "taxi_zone_lookup.csv", force, _load_lookup),
            _run_load(con, "zone_shape", shp, force, _load_shape),
        ]
    for r in results:
        print(f"{r['source_name']}: {r['status']}, {r['rows']:,} dòng", flush=True)
    return results


# ---------------------------------------------------------------- đối soát
def check_stage():
    """So từng tháng trong stage với file Parquet gốc: số dòng và tổng total_amount."""
    with connect() as con:
        months = [r[0] for r in con.execute(
            "SELECT DISTINCT source_file FROM stage.trips_raw ORDER BY 1").fetchall()]
        if not months:
            raise ValueError("Stage chưa có dữ liệu chuyến đi")
        files = [(config.RAW_DIR / f"yellow_tripdata_{m}.parquet").as_posix() for m in months]
        return con.execute(f"""
            WITH src AS (
                SELECT regexp_extract(filename, '(\\d{{4}}-\\d{{2}})\\.parquet', 1) AS source_file,
                       count(*) AS source_rows, sum(CAST(total_amount AS DECIMAL(18,2))) AS source_amount
                FROM read_parquet({files}, filename = true, union_by_name = true) GROUP BY 1),
            stg AS (
                SELECT source_file, count(*) AS stage_rows,
                       sum(CAST(total_amount AS DECIMAL(18,2))) AS stage_amount,
                       count(DISTINCT source_row) AS distinct_rows
                FROM stage.trips_raw GROUP BY 1)
            SELECT source_file, source_rows, stage_rows, source_amount, stage_amount,
                   source_rows = stage_rows AND source_amount = stage_amount
                       AND stage_rows = distinct_rows AS ok
            FROM src FULL JOIN stg USING (source_file) ORDER BY 1""").df()
