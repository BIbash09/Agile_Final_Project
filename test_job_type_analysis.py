import pandas as pd
import pytest

from analysis import calculate_job_type_analysis


def test_job_type_analysis_counts_distinct_filings():
    data = pd.DataFrame(
        {
            "Job Filing Number": ["A", "A", "B", "C"],
            "Job Type": [
                "Alteration",
                "Alteration",
                "New Building",
                "Alteration",
            ],
        }
    )

    result = calculate_job_type_analysis(data)

    alteration_count = result.loc[
        result["Job Type"] == "Alteration",
        "Distinct Filings",
    ].iloc[0]
    assert alteration_count == 2


def test_job_type_analysis_normalizes_and_removes_blank_values():
    data = pd.DataFrame(
        {
            "Job Filing Number": ["A", "B", "C", "D", "E"],
            "Job Type": [
                "Alteration",
                " Alteration ",
                None,
                "",
                "New Building",
            ],
        }
    )

    result = calculate_job_type_analysis(data)

    assert result["Distinct Filings"].sum() == 3
    assert result.loc[
        result["Job Type"] == "Alteration",
        "Distinct Filings",
    ].iloc[0] == 2


def test_job_type_analysis_requires_filing_identifier():
    data = pd.DataFrame({"Job Type": ["Alteration"]})

    with pytest.raises(KeyError, match="Job Filing Number"):
        calculate_job_type_analysis(data)
