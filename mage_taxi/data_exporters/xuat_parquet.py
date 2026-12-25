import pandas as pd

from mage_taxi.utils.export_parquet import export_all

if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter


@data_exporter
def xuat_parquet(*args, **kwargs):
    """Xuất Dim, bảng tổng hợp và cube ra thư mục export cho Power BI."""
    return pd.DataFrame(export_all())
