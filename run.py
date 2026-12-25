"""Lệnh chạy đồ án. Dùng Python của môi trường đồ án (đã kích hoạt venv).

    python run.py mage                      Mở giao diện Mage tại http://localhost:6789
    python run.py stage --months 2023-01    Nạp stage không qua Mage (một tháng, nhiều tháng hoặc all)
    python run.py dds                       Nạp Stage -> DDS (chỉ các tháng mới) và kiểm thử
    python run.py olap                      Dựng bảng tổng hợp, cube và xuất Parquet cho Power BI
    python run.py dbt test                  Chạy một lệnh dbt bất kỳ
    python run.py status                    Xem trạng thái các nguồn đã nạp
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
os.environ.setdefault("PYTHONUTF8", "1")  # tránh lỗi tiếng Việt trên Windows

if sys.version_info[:2] != (3, 11):
    sys.exit(f"Đang dùng Python {sys.version.split()[0]} ({sys.executable}).\n"
             "Hãy kích hoạt môi trường đồ án trước: C:\\venvs\\bi\\Scripts\\Activate.ps1")
try:
    import duckdb  # noqa: F401
    import pyproj, shapefile, shapely  # noqa: F401,E401
except ImportError as e:
    sys.exit(f"Thiếu thư viện: {e.name}. Chạy: python -m pip install -r requirements.txt")

sys.path.insert(0, str(ROOT))
from mage_taxi.utils import config, load_stage, warehouse  # noqa: E402


def tool(name: str) -> str:
    path = shutil.which(name, path=str(Path(sys.executable).parent))
    return path or sys.exit(f"Không tìm thấy lệnh '{name}' trong môi trường đồ án")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mage")
    m.add_argument("--port", default="6789")
    s = sub.add_parser("stage")
    s.add_argument("--months", default="2023-01")
    s.add_argument("--force", action="store_true", help="nạp lại dù file không đổi")
    f = sub.add_parser("dds")
    f.add_argument("--full-refresh", action="store_true",
                   help="dựng lại toàn bộ Fact, cần khi đổi luật hoặc đổi ranh giới nhóm trong Dim")
    sub.add_parser("olap")
    sub.add_parser("status")
    d = sub.add_parser("dbt")
    d.add_argument("args", nargs=argparse.REMAINDER)
    a = p.parse_args()

    os.environ.setdefault("DBT_SEND_ANONYMOUS_USAGE_STATS", "false")
    if a.cmd != "status":
        warehouse.init_warehouse()
    if a.cmd == "mage":
        return subprocess.call([tool("mage"), "start", "mage_taxi", "--port", a.port], cwd=ROOT)
    if a.cmd in ("dbt", "dds", "olap"):
        if a.cmd == "dbt":
            args = a.args
        elif a.cmd == "dds":
            args = ["build", "--exclude", "source:stage", "path:models/olap",
                    *(["--full-refresh"] if a.full_refresh else [])]
        else:
            args = ["build", "--select", "path:models/olap"]
        code = subprocess.call([tool("dbt"), *args, "--profiles-dir", "."],
                               cwd=ROOT / "mage_taxi" / "dbt" / "taxi")
        if code == 0 and a.cmd == "olap":
            from mage_taxi.utils.export_parquet import export_all
            export_all()
        return code
    if a.cmd == "stage":
        print("Kho:", config.WAREHOUSE)
        load_stage.load_zones(a.force)
        load_stage.load_trips(a.months, a.force)
        df = load_stage.check_stage()
        print(df.to_string(index=False))
        print(f"Tổng: {int(df.stage_rows.sum()):,} dòng.", "ĐẠT" if df.ok.all() else "KHÔNG ĐẠT")
        return 0 if df.ok.all() else 1
    with warehouse.connect() as con:
        print(con.execute("SELECT source_name, status, lset, source_rows, loaded_rows, message "
                          "FROM etl.metadata ORDER BY 1").df().to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
