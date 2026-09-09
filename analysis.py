

import pandas as pd

APPROVED_STATUSES = frozenset(
    {
        "Approved",
        "PAA Approved",
        "LOC Issued",
        "Permit Entire",
        "Permit Issued",
        "CO Issued",
        "TA Certificate of Operation Issued",
        "PA Certificate of Operation Issued",
        "Full Demolition Signed-off",
    }
)


REQUIRED_COLUMNS = ["Filing Status", "Filing Date", "Approved Date"]


def _processing_days(dob_jobs):

    time_taken = dob_jobs["Approved Date"] - dob_jobs["Filing Date"]
    days_taken = time_taken.dt.total_seconds() / 86400
    return days_taken.dropna()


def calculate_overview_kpis(dob_jobs):

   
    for column_name in REQUIRED_COLUMNS:
        if column_name not in dob_jobs.columns:
            raise KeyError(f"Required column '{column_name}' is missing.")

    total_filings = len(dob_jobs)

    status_counts = dob_jobs["Filing Status"].value_counts().to_dict()


    approved_count = int(dob_jobs["Filing Status"].isin(APPROVED_STATUSES).sum())

    if total_filings > 0:
        approval_rate_percent = round(approved_count / total_filings * 100, 1)
    else:
        approval_rate_percent = None

    days_taken = _processing_days(dob_jobs)

  
    negative_duration_count = int((days_taken < 0).sum())
    valid_days_taken = days_taken[days_taken >= 0]

   
    if len(valid_days_taken) > 0:
        median_processing_days = float(valid_days_taken.median())
    else:
        median_processing_days = None

    return {
        "total_filings": total_filings,
        "status_counts": status_counts,
        "approved_count": approved_count,
        "approval_rate_percent": approval_rate_percent,
        "median_processing_days": median_processing_days,
        "filings_with_processing_time": int(len(valid_days_taken)),
        "negative_duration_count": negative_duration_count,
    }

def calculate_application_trends(dob_jobs):
    """
    Calculate monthly application counts based on Filing Date.

    Returns:
        pandas.DataFrame with:
        - Month
        - Applications
    """

    if "Filing Date" not in dob_jobs.columns:
        raise KeyError("Required column 'Filing Date' is missing.")

    filing_dates = pd.to_datetime(
        dob_jobs["Filing Date"],
        format="mixed",
        errors="coerce"
    )

    monthly_trends = (
        filing_dates
        .dropna()
        .dt.to_period("M")
        .value_counts()
        .sort_index()
        .rename_axis("Month")
        .reset_index(name="Applications")
    )

    monthly_trends["Month"] = monthly_trends["Month"].astype(str)

    return monthly_trends

print("Analysis file is working successfully!")



# US-06 — Job Type Analysis


def calculate_job_type_analysis(dob_jobs):
    """
    Calculate the number of applications for each job type.
    """

    if "Job Type" not in dob_jobs.columns:
        raise KeyError("Required column 'Job Type' is missing.")

    job_type_data = dob_jobs[
        dob_jobs["Job Type"].notna()
        & (dob_jobs["Job Type"].str.strip() != "")
    ].copy()

    job_type_summary = (
        job_type_data["Job Type"]
        .value_counts()
        .rename_axis("Job Type")
        .reset_index(name="Applications")
    )

    job_type_summary = job_type_summary.sort_values(
        "Applications",
        ascending=False
    ).reset_index(drop=True)

    return job_type_summary
