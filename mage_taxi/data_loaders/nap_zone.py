import pandas as pd

from mage_taxi.utils.load_stage import load_zones

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader


@data_loader
def nap_zone(*args, **kwargs):
    """Nạp Taxi Zone Lookup (CSV) và tâm các zone (Shapefile) vào stage."""
    return pd.DataFrame(load_zones(force=str(kwargs.get('force', False)).lower() == 'true'))
