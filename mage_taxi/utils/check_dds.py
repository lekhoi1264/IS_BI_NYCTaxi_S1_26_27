"""Đọc bảng đối soát Stage = Fact + Reject (view etl.dds_reconciliation do dbt tạo)."""
from mage_taxi.utils.warehouse import connect


def check_dds():
    with connect() as con:
        df = con.execute("SELECT * FROM etl.dds_reconciliation ORDER BY source_file").df()
    if df.empty:
        raise ValueError("DDS chưa có dữ liệu")
    print(f"Stage {int(df.stage_rows.sum()):,} = Fact {int(df.fact_rows.sum()):,} "
          f"+ Reject {int(df.reject_rows.sum()):,}; số chuyến {int(df.trips.sum()):,}", flush=True)
    return df
