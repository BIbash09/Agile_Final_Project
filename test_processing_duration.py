import pandas as pd
import pytest

from analysis import calculate_processing_duration


def test_processing_duration_calculates_days():
    data = pd.DataFrame({
        "Filing Date": ["2026-01-01"],
        "Approved Date": ["2026-01-06"]
    })

    result = calculate_processing_duration(data)

    assert result["Processing Days"].iloc[0] == 5


def test_processing_duration_excludes_missing_dates():
    data = pd.DataFrame({
        "Filing Date": ["2026-01-01", "2026-01-02"],
        "Approved Date": ["2026-01-06", None]
    })

    result = calculate_processing_duration(data)

    assert len(result) == 1
    assert result["Processing Days"].iloc[0] == 5


def test_processing_duration_excludes_negative_values():
    data = pd.DataFrame({
        "Filing Date": ["2026-01-10", "2026-01-01"],
        "Approved Date": ["2026-01-05", "2026-01-06"]
    })

    result = calculate_processing_duration(data)

    assert len(result) == 1
    assert result["Processing Days"].iloc[0] == 5


def test_processing_duration_requires_date_columns():
    data = pd.DataFrame({
        "Borough": ["Manhattan"]
    })

    with pytest.raises(KeyError):
        calculate_processing_duration(data)