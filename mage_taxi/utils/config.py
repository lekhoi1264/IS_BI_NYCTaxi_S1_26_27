"""Cấu hình đường dẫn dùng chung cho Mage, dbt và các script.

Thứ tự ưu tiên: biến môi trường > file .env ở thư mục gốc repo > giá trị mặc định.
"""
import os
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parents[2]


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = (x.strip() for x in line.split("=", 1))
        value = value.strip("\"'")
        if value:
            os.environ.setdefault(key, value)


_load_dotenv(REPO_DIR / ".env")

_default_home = "C:/bi_taxi" if os.name == "nt" else str(Path.home() / "bi_taxi")
BI_HOME = Path(os.environ.get("BI_HOME", _default_home))
RAW_DIR = Path(os.environ.get("BI_RAW_DIR", REPO_DIR / "data" / "raw"))
REF_DIR = REPO_DIR / "data" / "ref"
WAREHOUSE = BI_HOME / "warehouse.duckdb"
TMP_DIR = BI_HOME / "tmp"
EXPORT_DIR = BI_HOME / "export"
MEMORY_LIMIT = os.environ.get("BI_MEMORY_LIMIT", "4GB")

# dbt (profiles.yml) đọc các biến này
os.environ["BI_WAREHOUSE"] = WAREHOUSE.as_posix()
os.environ["BI_TMP_DIR"] = TMP_DIR.as_posix()
os.environ["BI_EXPORT_DIR"] = EXPORT_DIR.as_posix()
os.environ["BI_MEMORY_LIMIT"] = MEMORY_LIMIT


def make_dirs() -> None:
    for d in (BI_HOME, TMP_DIR, EXPORT_DIR):
        d.mkdir(parents=True, exist_ok=True)
