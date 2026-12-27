from mage_taxi.utils.run_pipeline import run_and_wait

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom


@custom
def chay(*args, **kwargs):
    """Source -> Stage. Mặc định months = all: file đã nạp và không đổi được bỏ qua."""
    return run_and_wait('p01_nap_stage', {
        'months': kwargs.get('months', 'all'),
        'force': kwargs.get('force', False),
    })
