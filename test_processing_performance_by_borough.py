import pandas as pd
import pytest

from analysis import calculate_processing_performance_by_borough


def test_processing_performance_by_borough_calculates_stats():
    data = pd.DataFrame({
        "Borough": ["Manhattan", "Manhattan", "Brooklyn"],
        "Filing Date": ["2026-01-01", "2026-01-01", "2026-01-01"],
        "Approved Date": ["2026-01-11", "2026-01-21", "2026-01-16"],
    })

    result = calculate_processing_performance_by_borough(data)

    assert len(result) == 2

    manhattan = result[result["Borough"] == "Manhattan"].iloc[0]
    assert manhattan["Applications"] == 2
    assert manhattan["Average Days"] == 15.0
    assert manhattan["Median Days"] == 15.0
    assert manhattan["Minimum Days"] == 10.0
    assert manhattan["Maximum Days"] == 20.0

    brooklyn = result[result["Borough"] == "Brooklyn"].iloc[0]
    assert brooklyn["Applications"] == 1
    assert brooklyn["Average Days"] == 15.0


def test_processing_performance_by_borough_excludes_missing_dates():
    data = pd.DataFrame({
        "Borough": ["Manhattan", "Manhattan"],
        "Filing Date": ["2026-01-01", "2026-01-02"],
        "Approved Date": ["2026-01-06", None],
    })

    result = calculate_processing_performance_by_borough(data)

    assert len(result) == 1
    assert result.iloc[0]["Applications"] == 1
    assert result.iloc[0]["Median Days"] == 5.0


def test_processing_performance_by_borough_excludes_negative_durations():
    data = pd.DataFrame({
        "Borough": ["Manhattan", "Manhattan"],
        "Filing Date": ["2026-01-10", "2026-01-01"],
        "Approved Date": ["2026-01-05", "2026-01-06"],
    })

    result = calculate_processing_performance_by_borough(data)

    assert len(result) == 1
    assert result.iloc[0]["Applications"] == 1
    assert result.iloc[0]["Median Days"] == 5.0


def test_processing_performance_by_borough_excludes_missing_borough():
    data = pd.DataFrame({
        "Borough": ["Manhattan", None, "  "],
        "Filing Date": ["2026-01-01", "2026-01-01", "2026-01-01"],
        "Approved Date": ["2026-01-06", "2026-01-06", "2026-01-06"],
    })

    result = calculate_processing_performance_by_borough(data)

    assert len(result) == 1
    assert result.iloc[0]["Borough"] == "Manhattan"


def test_processing_performance_by_borough_counts_above_citywide_median():
    data = pd.DataFrame({
        "Borough": ["Manhattan", "Manhattan", "Brooklyn", "Brooklyn"],
        "Filing Date": [
            "2026-01-01", "2026-01-01", "2026-01-01", "2026-01-01"
        ],
        "Approved Date": [
            "2026-01-06",   # 5 days  (Manhattan)
            "2026-01-31",   # 30 days (Manhattan)
            "2026-01-11",   # 10 days (Brooklyn)
            "2026-01-21",   # 20 days (Brooklyn)
        ],
    })

    result = calculate_processing_performance_by_borough(data)

    # Citywide median = (5, 10, 20, 30) -> median = 15.0
    # Manhattan: 5 (below), 30 (above) -> 1 above
    # Brooklyn:  10 (below), 20 (above) -> 1 above
    manhattan = result[result["Borough"] == "Manhattan"].iloc[0]
    assert manhattan["Above Citywide Median"] == 1

    brooklyn = result[result["Borough"] == "Brooklyn"].iloc[0]
    assert brooklyn["Above Citywide Median"] == 1


def test_processing_performance_by_borough_sorted_by_median_descending():
    data = pd.DataFrame({
        "Borough": ["Manhattan", "Brooklyn"],
        "Filing Date": ["2026-01-01", "2026-01-01"],
        "Approved Date": ["2026-01-06", "2026-01-31"],
    })

    result = calculate_processing_performance_by_borough(data)

    # Brooklyn median = 30, Manhattan median = 5
    assert result.iloc[0]["Borough"] == "Brooklyn"
    assert result.iloc[1]["Borough"] == "Manhattan"


def test_processing_performance_by_borough_returns_empty_for_no_valid_data():
    data = pd.DataFrame({
        "Borough": ["Manhattan"],
        "Filing Date": ["2026-01-01"],
        "Approved Date": [None],
    })

    result = calculate_processing_performance_by_borough(data)

    assert len(result) == 0
    assert list(result.columns) == [
        "Borough",
        "Applications",
        "Average Days",
        "Median Days",
        "Minimum Days",
        "Maximum Days",
        "Above Citywide Median",
    ]


def test_processing_performance_by_borough_requires_columns():
    data = pd.DataFrame({
        "Borough": ["Manhattan"],
        "Filing Date": ["2026-01-01"],
    })

    with pytest.raises(KeyError):
        calculate_processing_performance_by_borough(data)
