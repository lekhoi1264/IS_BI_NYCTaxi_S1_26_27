import pandas as pd

from mage_taxi.utils.load_stage import load_trips

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader


@data_loader
def nap_chuyen_di(*args, **kwargs):
    """Nạp các file tháng vào stage.trips_raw. File đã nạp và không đổi sẽ được bỏ qua.

    Biến pipeline: months = '2023-01' | '2023-01,2023-02' | 'all';  force = true để nạp lại.
    """
    return pd.DataFrame(load_trips(
        months=kwargs.get('months', '2023-01'),
        force=str(kwargs.get('force', False)).lower() == 'true',
    ))
