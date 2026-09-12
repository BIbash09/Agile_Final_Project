import pandas as pd

from analysis import generate_dashboard_insights


def test_generates_dashboard_insights():
    kpis = {
        "total_filings": 10,
        "approved_count": 6,
        "approval_rate_percent": 60.0,
        "median_processing_days": 12.0,
        "filings_with_processing_time": 8,
    }

    borough_summary = pd.DataFrame(
        {
            "Borough": ["Queens", "Brooklyn"],
            "Distinct Filings": [4, 3],
        }
    )

    job_type_summary = pd.DataFrame(
        {
            "Job Type": ["Alteration", "New Building"],
            "Distinct Filings": [6, 4],
        }
    )

    work_type_summary = pd.DataFrame(
        {
            "Work Type": [
                "General Construction",
                "Plumbing",
            ],
            "Distinct Filings": [7, 3],
        }
    )

    application_trends = pd.DataFrame(
        {
            "Month": ["2025-01", "2025-02"],
            "Distinct Filings": [5, 7],
        }
    )

    insights = generate_dashboard_insights(
        kpis,
        borough_summary,
        job_type_summary,
        work_type_summary,
        application_trends,
    )

    combined_text = " ".join(insights)

    assert len(insights) == 6
    assert "60.0%" in combined_text
    assert "Queens" in combined_text
    assert "Alteration" in combined_text
    assert "General Construction" in combined_text
    assert "2025-02" in combined_text


def test_returns_no_insights_for_empty_selection():
    kpis = {
        "total_filings": 0,
    }

    result = generate_dashboard_insights(
        kpis,
        pd.DataFrame(),
        pd.DataFrame(),
        pd.DataFrame(),
        pd.DataFrame(),
    )

    assert result == []