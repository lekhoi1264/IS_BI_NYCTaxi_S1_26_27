from mage_taxi.utils.run_pipeline import run_and_wait

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom


@custom
def chay(*args, **kwargs):
    """Stage -> DDS. Chỉ các tháng mới hoặc vừa nạp lại được đưa vào Fact."""
    return run_and_wait('p02_nap_dds')
