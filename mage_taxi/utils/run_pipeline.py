"""Chạy một pipeline Mage khác và chờ kết quả, dùng cho pipeline tự động p00_tu_dong."""
from datetime import datetime

import pandas as pd


def run_and_wait(pipeline_uuid: str, variables: dict = None) -> pd.DataFrame:
    """Chỉ trả về khi pipeline con COMPLETED. Lỗi hoặc bị hủy thì báo lỗi, các bước sau không chạy."""
    from mage_ai.orchestration.triggers.api import trigger_pipeline

    start = datetime.now()
    print(f"Bắt đầu {pipeline_uuid}, biến {variables or {}}", flush=True)
    run = trigger_pipeline(
        pipeline_uuid,
        variables=variables or {},
        check_status=True,
        error_on_failure=True,
        poll_interval=5,
        verbose=False,
    )
    status = run.status.value
    if status != "completed":
        raise RuntimeError(f"{pipeline_uuid} dừng với trạng thái {status}")
    seconds = round((datetime.now() - start).total_seconds())
    print(f"{pipeline_uuid} hoàn tất sau {seconds} giây", flush=True)
    return pd.DataFrame([{"pipeline": pipeline_uuid, "run_id": run.id, "status": status, "seconds": seconds}])
