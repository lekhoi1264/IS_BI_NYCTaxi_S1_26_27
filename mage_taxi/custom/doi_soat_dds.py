from mage_taxi.utils.check_dds import check_dds

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@custom
def doi_soat(*args, **kwargs):
    """Mỗi tháng: số dòng và tổng tiền của Stage phải bằng Fact + Reject."""
    df = check_dds()
    # Mage không lưu được kiểu Decimal
    return df.astype({c: float for c in ('stage_amount', 'reject_amount', 'fact_amount')})


@test
def stage_bang_fact_cong_reject(df, *args) -> None:
    sai = df.loc[~df['ok'].astype(bool), 'source_file'].tolist()
    assert not sai, f'Các tháng không khớp: {sai}'
