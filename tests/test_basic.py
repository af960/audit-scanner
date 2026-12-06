import pandas as pd

def test_pandas_is_installed():
    """Проверяем, что окружение настроено корректно и Pandas работает."""
    df = pd.DataFrame({"amount": [100, 200, 300]})
    assert not df.empty
    assert df["amount"].sum() == 600