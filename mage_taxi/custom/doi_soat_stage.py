from mage_taxi.utils.load_stage import check_stage

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@custom
def doi_soat(*args, **kwargs):
    """So số dòng và tổng total_amount của từng tháng với file Parquet gốc."""
    df = check_stage()
    # Mage không lưu được kiểu Decimal
    return df.astype({'source_amount': float, 'stage_amount': float})


@test
def khop_voi_nguon(df, *args) -> None:
    sai = df.loc[~df['ok'], 'source_file'].tolist()
    assert not sai, f'Các tháng không khớp với nguồn: {sai}'
