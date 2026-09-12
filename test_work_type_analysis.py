import pandas as pd
import pytest

from analysis import calculate_work_type_analysis


def test_work_type_analysis_counts_distinct_filings_and_overlaps():
    data = pd.DataFrame(
        {
            "Job Filing Number": ["A", "A", "B", "C"],
            "General Construction (Work Type)": ["YES", "YES", "NO", "NO"],
            "Plumbing (Work Type)": ["NO", "YES", "YES", "NO"],
        }
    )

    result = calculate_work_type_analysis(data).set_index("Work Type")

    assert result.loc["General Construction", "Distinct Filings"] == 1
    assert result.loc["Plumbing", "Distinct Filings"] == 2
    assert result.loc[
        "General Construction", "Share of Selected Filings (%)"
    ] == 33.3
    assert result.loc[
        "Plumbing", "Share of Selected Filings (%)"
    ] == 66.7


def test_work_type_analysis_accepts_cleaned_names_and_truthy_values():
    data = pd.DataFrame(
        {
            "Job Filing Number": ["A", "B", "C", "D", "E"],
            "solar_work_type": ["YES", "y", "X", "1", "NO"],
        }
    )

    result = calculate_work_type_analysis(data)

    assert result.iloc[0]["Work Type"] == "Solar"
    assert result.iloc[0]["Distinct Filings"] == 4


def test_work_type_analysis_requires_identifier_and_indicator_columns():
    with pytest.raises(KeyError, match="Job Filing Number"):
        calculate_work_type_analysis(
            pd.DataFrame({"Solar (Work Type)": ["YES"]})
        )

    with pytest.raises(KeyError, match="Work Type indicator"):
        calculate_work_type_analysis(
            pd.DataFrame({"Job Filing Number": ["A"]})
        )
