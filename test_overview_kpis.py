import pandas as pd

from analysis import calculate_overview_kpis


def test_overview_uses_distinct_filings_and_approved_date():
    data = pd.DataFrame(
        {
            "Job Filing Number": ["A", "A", "B", "C"],
            "Filing Status": ["Approved", "Permit Issued", "Approved", "Filed"],
            "Filing Date": [
                "2025-01-01",
                "2025-01-01",
                "2025-01-05",
                "2025-01-10",
            ],
            "Approved Date": [
                None,
                "2025-01-11",
                None,
                None,
            ],
            "Current Status Date": [
                "2025-01-02",
                "2025-01-12",
                "2025-01-06",
                "2025-01-10",
            ],
        }
    )

    result = calculate_overview_kpis(data)

    assert result["source_row_count"] == 4
    assert result["total_filings"] == 3
    assert result["approved_count"] == 1
    assert result["approval_rate_percent"] == 33.3
    assert result["median_processing_days"] == 10.0
    assert result["status_counts"]["Permit Issued"] == 1


def test_status_text_does_not_define_approval():
    data = pd.DataFrame(
        {
            "Job Filing Number": ["A", "B"],
            "Filing Status": ["Approved", "Filed"],
            "Filing Date": ["2025-01-01", "2025-01-01"],
            "Approved Date": [None, "2025-01-03"],
        }
    )

    result = calculate_overview_kpis(data)

    assert result["approved_count"] == 1
    assert result["approval_rate_percent"] == 50.0
