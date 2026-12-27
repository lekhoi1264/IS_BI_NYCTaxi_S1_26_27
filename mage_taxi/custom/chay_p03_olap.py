from mage_taxi.utils.run_pipeline import run_and_wait

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom


@custom
def chay(*args, **kwargs):
    """DDS -> OLAP, rồi xuất Parquet cho Power BI."""
    return run_and_wait('p03_olap')
