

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


# US-09 — Building and Dwelling Unit Changes
DWELLING_UNIT_CHANGE_COLUMNS = {
    "existing_dwelling_units": [
        "existing_dwelling_units",
        "Existing Dwelling Units",
    ],
    "proposed_dwelling_units": [
        "proposed_dwelling_units",
        "Proposed Dwelling Units",
    ],
    "existing_stories": [
        "existing_stories",
        "Existing Stories",
        "existing_no_of_stories",
        "Existing No. of Stories",
    ],
    "proposed_stories": [
        "proposed_no_of_stories",
        "Proposed No. of Stories",
        "proposed_stories",
        "Proposed Stories",
    ],
    "existing_height": [
        "existing_height",
        "Existing Height",
    ],
    "proposed_height": [
        "proposed_height",
        "Proposed Height",
    ],
    "borough": [
        "Borough",
        "borough",
    ],
}

DWELLING_UNIT_CHANGE_TYPES = [
    "Dwelling Unit Increase",
    "Dwelling Unit Decrease",
    "No Dwelling Unit Change",
]

NEW_BUILDING_JOB_TYPES = {"new building", "nb"}

JOB_TYPE_ALIASES = ["Job Type", "job_type"]


def _find_column(data, possible_names):
    """Return the first matching column name, or None if absent."""

    for column_name in possible_names:
        if column_name in data.columns:
            return column_name

    return None


def calculate_building_dwelling_changes(dob_jobs):
    """
    Calculate how filings change buildings and dwelling units.

    Compares the existing and proposed values recorded on each job
    application for dwelling units, number of stories, and building
    height. Dwelling units are the core measure: the function reports
    how many units applications add or remove citywide and per borough.

    Args:
        dob_jobs: DataFrame with dwelling unit columns (required) and
            optionally story, height, and borough columns. Both the
            original DOB NOW column names and standardized snake_case
            names are supported.

    Returns:
        dict with:
        - total_applications: rows analyzed
        - dwelling_unit_filings: rows where existing and proposed
          dwelling units are both present
        - applications_with_unit_increase / _decrease / _no_change
        - units_added, units_removed, net_dwelling_unit_change
        - average_unit_change, median_unit_change
        - story_change_count (None when story columns are missing)
        - height_change_count (None when height columns are missing)
        - new_building_fill_count: new-building rows where a blank
          existing unit value was treated as zero
        - change_type_summary: DataFrame with applications per change type
        - borough_summary: DataFrame with unit changes per borough
          (empty when the borough column is missing)
    """

    existing_units_column = _find_column(
        dob_jobs,
        DWELLING_UNIT_CHANGE_COLUMNS["existing_dwelling_units"],
    )

    proposed_units_column = _find_column(
        dob_jobs,
        DWELLING_UNIT_CHANGE_COLUMNS["proposed_dwelling_units"],
    )

    if existing_units_column is None or proposed_units_column is None:
        raise KeyError(
            "Required dwelling unit columns are missing: "
            f"{DWELLING_UNIT_CHANGE_COLUMNS['existing_dwelling_units']} "
            f"and {DWELLING_UNIT_CHANGE_COLUMNS['proposed_dwelling_units']}"
        )

    building_changes = pd.DataFrame(
        {
            "_existing_units": pd.to_numeric(
                dob_jobs[existing_units_column], errors="coerce"
            ),
            "_proposed_units": pd.to_numeric(
                dob_jobs[proposed_units_column], errors="coerce"
            ),
        },
        index=dob_jobs.index,
    )

    # New buildings have no existing units, so a blank existing value is
    # treated as zero when the job type is a new building and the proposed
    # value is present. This keeps new housing construction visible in the
    # totals instead of being dropped as an incomplete pair.
    job_type_column = _find_column(dob_jobs, JOB_TYPE_ALIASES)

    is_new_building = pd.Series(False, index=dob_jobs.index)

    if job_type_column is not None:
        is_new_building = (
            dob_jobs[job_type_column]
            .astype("string")
            .str.strip()
            .str.lower()
            .isin(NEW_BUILDING_JOB_TYPES)
            .fillna(False)
        )

    new_building_rows_filled = (
        building_changes["_existing_units"].isna()
        & is_new_building
        & building_changes["_proposed_units"].notna()
    )

    new_building_fill_count = int(new_building_rows_filled.sum())

    building_changes.loc[
        new_building_rows_filled,
        "_existing_units",
    ] = 0

    dwelling_unit_filings = building_changes.dropna(
        subset=["_existing_units", "_proposed_units"]
    )

    dwelling_unit_filings = dwelling_unit_filings.assign(
        _unit_change=(
            dwelling_unit_filings["_proposed_units"]
            - dwelling_unit_filings["_existing_units"]
        )
    )

    applications_with_unit_increase = int(
        (dwelling_unit_filings["_unit_change"] > 0).sum()
    )

    applications_with_unit_decrease = int(
        (dwelling_unit_filings["_unit_change"] < 0).sum()
    )

    applications_with_no_unit_change = int(
        (dwelling_unit_filings["_unit_change"] == 0).sum()
    )

    units_added = int(
        dwelling_unit_filings.loc[
            dwelling_unit_filings["_unit_change"] > 0,
            "_unit_change",
        ].sum()
    )

    units_removed = int(
        -dwelling_unit_filings.loc[
            dwelling_unit_filings["_unit_change"] < 0,
            "_unit_change",
        ].sum()
    )

    net_dwelling_unit_change = units_added - units_removed

    if len(dwelling_unit_filings) > 0:
        average_unit_change = float(
            dwelling_unit_filings["_unit_change"].mean()
        )
        median_unit_change = float(
            dwelling_unit_filings["_unit_change"].median()
        )
    else:
        average_unit_change = None
        median_unit_change = None

    change_counts = {
        "Dwelling Unit Increase": applications_with_unit_increase,
        "Dwelling Unit Decrease": applications_with_unit_decrease,
        "No Dwelling Unit Change": applications_with_no_unit_change,
    }

    change_type_summary = pd.DataFrame(
        {
            "Dwelling Unit Change": DWELLING_UNIT_CHANGE_TYPES,
            "Applications": [
                change_counts[change_type]
                for change_type in DWELLING_UNIT_CHANGE_TYPES
            ],
        }
    )

    story_change_count = None

    existing_stories_column = _find_column(
        dob_jobs,
        DWELLING_UNIT_CHANGE_COLUMNS["existing_stories"],
    )

    proposed_stories_column = _find_column(
        dob_jobs,
        DWELLING_UNIT_CHANGE_COLUMNS["proposed_stories"],
    )

    if existing_stories_column is not None and proposed_stories_column is not None:
        story_pairs = pd.DataFrame(
            {
                "existing": pd.to_numeric(
                    dob_jobs[existing_stories_column], errors="coerce"
                ),
                "proposed": pd.to_numeric(
                    dob_jobs[proposed_stories_column], errors="coerce"
                ),
            }
        ).dropna()

        story_change_count = int(
            (story_pairs["proposed"] != story_pairs["existing"]).sum()
        )

    height_change_count = None

    existing_height_column = _find_column(
        dob_jobs,
        DWELLING_UNIT_CHANGE_COLUMNS["existing_height"],
    )

    proposed_height_column = _find_column(
        dob_jobs,
        DWELLING_UNIT_CHANGE_COLUMNS["proposed_height"],
    )

    if existing_height_column is not None and proposed_height_column is not None:
        height_pairs = pd.DataFrame(
            {
                "existing": pd.to_numeric(
                    dob_jobs[existing_height_column], errors="coerce"
                ),
                "proposed": pd.to_numeric(
                    dob_jobs[proposed_height_column], errors="coerce"
                ),
            }
        ).dropna()

        height_change_count = int(
            (height_pairs["proposed"] != height_pairs["existing"]).sum()
        )

    borough_column = _find_column(
        dob_jobs,
        DWELLING_UNIT_CHANGE_COLUMNS["borough"],
    )

    borough_summary = pd.DataFrame(
        columns=[
            "Borough",
            "Applications",
            "Units Added",
            "Units Removed",
            "Net Dwelling Units",
            "Median Unit Change",
        ]
    )

    if borough_column is not None and not dwelling_unit_filings.empty:
        borough_values = dob_jobs.loc[
            dwelling_unit_filings.index,
            borough_column,
        ].astype("string").str.strip()

        borough_data = dwelling_unit_filings.assign(
            _borough=borough_values
        ).dropna(
            subset=["_borough"]
        )

        borough_data = borough_data[
            borough_data["_borough"] != ""
        ]

        if not borough_data.empty:
            borough_summary = (
                borough_data.groupby("_borough")
                .agg(
                    Applications=("_unit_change", "size"),
                    **{
                        "Units Added": ("_unit_change", lambda values: int(values[values > 0].sum())),
                        "Units Removed": ("_unit_change", lambda values: int(-values[values < 0].sum())),
                        "Net Dwelling Units": ("_unit_change", "sum"),
                        "Median Unit Change": ("_unit_change", "median"),
                    },
                )
                .rename_axis("Borough")
                .reset_index()
            )

            borough_summary["Net Dwelling Units"] = (
                borough_summary["Net Dwelling Units"].astype(int)
            )

            borough_summary["Median Unit Change"] = (
                borough_summary["Median Unit Change"].round(1)
            )

            borough_summary = borough_summary.sort_values(
                "Net Dwelling Units",
                ascending=False,
            ).reset_index(drop=True)

    return {
        "total_applications": int(len(dob_jobs)),
        "dwelling_unit_filings": int(len(dwelling_unit_filings)),
        "applications_with_unit_increase": applications_with_unit_increase,
        "applications_with_unit_decrease": applications_with_unit_decrease,
        "applications_with_no_unit_change": applications_with_no_unit_change,
        "units_added": units_added,
        "units_removed": units_removed,
        "net_dwelling_unit_change": net_dwelling_unit_change,
        "average_unit_change": average_unit_change,
        "median_unit_change": median_unit_change,
        "story_change_count": story_change_count,
        "height_change_count": height_change_count,
        "new_building_fill_count": new_building_fill_count,
        "change_type_summary": change_type_summary,
        "borough_summary": borough_summary,
    }




# US-11 — Application Processing Duration


def calculate_processing_duration(dob_jobs):
    """
    Calculate valid application processing duration in days.

    Processing duration is calculated as:
    Approved Date - Filing Date

    Applications with missing dates or negative durations are excluded.
    """

    required_columns = ["Filing Date", "Approved Date"]

    for column_name in required_columns:
        if column_name not in dob_jobs.columns:
            raise KeyError(f"Required column '{column_name}' is missing.")

    processing_data = dob_jobs[required_columns].copy()

    # Convert required date columns to datetime
    for column_name in required_columns:
        processing_data[column_name] = pd.to_datetime(
            processing_data[column_name],
            format="mixed",
            errors="coerce"
        )

    # Calculate processing duration in days
    processing_data["Processing Days"] = (
        processing_data["Approved Date"]
        - processing_data["Filing Date"]
    ).dt.total_seconds() / 86400

    # Remove applications with missing or invalid durations
    processing_data = processing_data.dropna(
        subset=["Processing Days"]
    )

    processing_data = processing_data[
        processing_data["Processing Days"] >= 0
    ].copy()

    return processing_data


# US-12 — Processing Performance by Borough


def calculate_processing_performance_by_borough(dob_jobs):
    """
    Calculate application processing duration statistics for each borough.

    Processing duration is calculated as:
        Approved Date - Filing Date

    Applications with missing dates or negative durations are excluded.
    The result is grouped by borough and includes count, average, median,
    minimum, and maximum processing days, plus the number of applications
    that exceed the citywide median processing time.

    Args:
        dob_jobs: DataFrame with at least the 'Borough', 'Filing Date',
            and 'Approved Date' columns.

    Returns:
        pandas.DataFrame with one row per borough containing:
        - Borough
        - Applications (valid filings with a processing duration)
        - Average Days
        - Median Days
        - Minimum Days
        - Maximum Days
        - Above Citywide Median (count of applications exceeding
          the citywide median processing time)
        Rows are sorted by Median Days in descending order.
    """

    required_columns = ["Borough", "Filing Date", "Approved Date"]

    for column_name in required_columns:
        if column_name not in dob_jobs.columns:
            raise KeyError(f"Required column '{column_name}' is missing.")

    processing_data = dob_jobs[required_columns].copy()

    # Convert date columns to datetime
    for column_name in ["Filing Date", "Approved Date"]:
        processing_data[column_name] = pd.to_datetime(
            processing_data[column_name],
            format="mixed",
            errors="coerce"
        )

    # Calculate processing duration in days
    processing_data["Processing Days"] = (
        processing_data["Approved Date"]
        - processing_data["Filing Date"]
    ).dt.total_seconds() / 86400

    # Remove applications with missing or invalid durations
    processing_data = processing_data.dropna(
        subset=["Processing Days"]
    )

    processing_data = processing_data[
        processing_data["Processing Days"] >= 0
    ].copy()

    # Clean borough values
    processing_data["Borough"] = (
        processing_data["Borough"].astype("string").str.strip()
    )

    processing_data = processing_data[
        processing_data["Borough"].notna()
        & (processing_data["Borough"] != "")
    ].copy()

    if processing_data.empty:
        return pd.DataFrame(
            columns=[
                "Borough",
                "Applications",
                "Average Days",
                "Median Days",
                "Minimum Days",
                "Maximum Days",
                "Above Citywide Median",
            ]
        )

    # Citywide median for comparison
    citywide_median = processing_data["Processing Days"].median()

    borough_performance = processing_data.groupby("Borough").agg(
        Applications=("Processing Days", "size"),
        **{
            "Average Days": ("Processing Days", "mean"),
            "Median Days": ("Processing Days", "median"),
            "Minimum Days": ("Processing Days", "min"),
            "Maximum Days": ("Processing Days", "max"),
        },
    )

    # Count applications exceeding the citywide median
    above_median = processing_data.assign(
        _above_median=processing_data["Processing Days"] > citywide_median
    ).groupby("Borough")["_above_median"].sum().astype(int)

    borough_performance["Above Citywide Median"] = above_median

    # Round numeric columns
    for column_name in [
        "Average Days",
        "Median Days",
        "Minimum Days",
        "Maximum Days",
    ]:
        borough_performance[column_name] = (
            borough_performance[column_name].round(1)
        )

    borough_performance["Applications"] = (
        borough_performance["Applications"].astype(int)
    )

    borough_performance = (
        borough_performance
        .rename_axis("Borough")
        .reset_index()
    )

    borough_performance = (
        borough_performance[
            [
                "Borough",
                "Applications",
                "Average Days",
                "Median Days",
                "Minimum Days",
                "Maximum Days",
                "Above Citywide Median",
            ]
        ]
        .sort_values("Median Days", ascending=False)
        .reset_index(drop=True)
    )

    return borough_performance

def prepare_geographic_application_map(data):
    """
    Prepare NYC DOB NOW application data for geographic mapping.

    Keeps records with valid latitude and longitude values and
    returns the geographic fields needed for the application map.
    """

    map_data = data.copy()

    # Convert coordinates to numeric values
    map_data["Latitude"] = pd.to_numeric(
        map_data["Latitude"],
        errors="coerce"
    )

    map_data["Longitude"] = pd.to_numeric(
        map_data["Longitude"],
        errors="coerce"
    )

    # Remove records without valid coordinates
    map_data = map_data.dropna(
        subset=["Latitude", "Longitude"]
    )

    # Keep valid NYC coordinate ranges
    map_data = map_data[
        map_data["Latitude"].between(-90, 90)
        & map_data["Longitude"].between(-180, 180)
    ]

    return map_data