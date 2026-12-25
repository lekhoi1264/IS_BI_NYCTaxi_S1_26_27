from mage_taxi.utils.warehouse import init_warehouse

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader


@data_loader
def khoi_tao(*args, **kwargs):
    """Tạo file kho, các schema (etl, stage, dds, olap) và bảng metadata nếu chưa có."""
    return init_warehouse()
