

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


BOROUGH_REQUIRED_COLUMNS = ["Borough", "Filing Status"]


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

def calculate_borough_analysis(dob_jobs):
    """
    Calculate application metrics for each borough.

    Args:
        dob_jobs: DataFrame with at least the 'Borough' and
            'Filing Status' columns.

    Returns:
        pandas.DataFrame with one row per borough containing:
        - Borough
        - Applications (total filings)
        - Approved (filings in an approved status)
        - Approval Rate (%)
        - Median Days to Approval
        - Share of Applications (%)
        Rows are sorted by Applications in descending order.
    """

    for column_name in BOROUGH_REQUIRED_COLUMNS:
        if column_name not in dob_jobs.columns:
            raise KeyError(f"Required column '{column_name}' is missing.")

    borough_data = dob_jobs.copy()

    borough_data["Borough"] = borough_data["Borough"].str.strip()

    borough_data = borough_data[
        borough_data["Borough"].notna()
        & (borough_data["Borough"] != "")
    ]

    if borough_data.empty:
        return pd.DataFrame(
            columns=[
                "Borough",
                "Applications",
                "Approved",
                "Approval Rate (%)",
                "Median Days to Approval",
                "Share of Applications (%)",
            ]
        )

    total_applications = len(borough_data)

    borough_data["_is_approved"] = borough_data["Filing Status"].isin(
        APPROVED_STATUSES
    )

    if {"Filing Date", "Approved Date"}.issubset(borough_data.columns):
        for column in ["Filing Date", "Approved Date"]:
            if not pd.api.types.is_datetime64_any_dtype(borough_data[column]):
                borough_data[column] = pd.to_datetime(
                    borough_data[column],
                    format="mixed",
                    errors="coerce"
                )

        borough_data["_days_to_approval"] = (
            (borough_data["Approved Date"] - borough_data["Filing Date"])
            .dt.total_seconds() / 86400
        )

        borough_data.loc[
            borough_data["_days_to_approval"] < 0,
            "_days_to_approval"
        ] = float("nan")
    else:
        borough_data["_days_to_approval"] = float("nan")

    borough_summary = borough_data.groupby("Borough").agg(
        Applications=("_is_approved", "size"),
        Approved=("_is_approved", "sum"),
        **{"Median Days to Approval": ("_days_to_approval", "median")},
    )

    borough_summary["Approved"] = borough_summary["Approved"].astype(int)

    borough_summary["Median Days to Approval"] = (
        borough_summary["Median Days to Approval"].round(1)
    )

    borough_summary["Approval Rate (%)"] = (
        borough_summary["Approved"]
        / borough_summary["Applications"]
        * 100
    ).round(1)

    borough_summary["Share of Applications (%)"] = (
        borough_summary["Applications"]
        / total_applications
        * 100
    ).round(1)

    borough_summary = (
        borough_summary
        .rename_axis("Borough")
        .reset_index()
    )

    borough_summary = (
        borough_summary[
            [
                "Borough",
                "Applications",
                "Approved",
                "Approval Rate (%)",
                "Median Days to Approval",
                "Share of Applications (%)",
            ]
        ]
        .sort_values("Applications", ascending=False)
        .reset_index(drop=True)
    )

    return borough_summary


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


# US-08 — Construction Cost and Scale Analysis
def calculate_construction_cost_scale(dob_jobs):
    """
    Calculate construction cost and floor area statistics.

    Supports both the original DOB NOW column names and
    standardized snake_case column names.

    Missing values are excluded from calculations.
    Extreme values are identified using the IQR method.
    """

    def get_column(data, possible_names):
        for column_name in possible_names:
            if column_name in data.columns:
                return data[column_name]

        raise KeyError(
            f"None of the required columns were found: {possible_names}"
        )

    def prepare_numeric_column(series):
        return pd.to_numeric(
            series,
            errors="coerce"
        ).dropna()

    def count_iqr_outliers(series):
        if len(series) < 4:
            return 0

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        return int(
            ((series < lower_bound) | (series > upper_bound)).sum()
        )

    cost = prepare_numeric_column(
        get_column(
            dob_jobs,
            ["initial_cost", "Initial Cost"]
        )
    )

    floor_area = prepare_numeric_column(
        get_column(
            dob_jobs,
            [
                "total_construction_floor_area",
                "Total Construction Floor Area"
            ]
        )
    )

    return {
        "cost_average": cost.mean(),
        "cost_median": cost.median(),
        "cost_count": len(cost),
        "cost_outlier_count": count_iqr_outliers(cost),

        "floor_area_average": floor_area.mean(),
        "floor_area_median": floor_area.median(),
        "floor_area_count": len(floor_area),
        "floor_area_outlier_count": count_iqr_outliers(floor_area),
    }