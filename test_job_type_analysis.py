import pandas as pd

from analysis import calculate_job_type_analysis


def test_job_type_analysis_counts_applications():
    data = pd.DataFrame({
        "Job Type": [
            "Alteration",
            "Alteration",
            "New Building",
            "Plumbing"
        ]
    })

    result = calculate_job_type_analysis(data)

    alteration_count = result.loc[
        result["Job Type"] == "Alteration",
        "Applications"
    ].iloc[0]

    assert alteration_count == 2


def test_job_type_analysis_removes_missing_values():
    data = pd.DataFrame({
        "Job Type": [
            "Alteration",
            None,
            "",
            "New Building"
        ]
    })

    result = calculate_job_type_analysis(data)

    assert result["Applications"].sum() == 2


def test_job_type_analysis_requires_job_type_column():
    data = pd.DataFrame({
        "Borough": ["Bronx", "Manhattan"]
    })

    try:
        calculate_job_type_analysis(data)
        assert False
    except KeyError:
        assert True