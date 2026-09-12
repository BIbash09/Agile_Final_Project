"""Reusable analysis functions for the NYC DOB NOW dashboard."""

import pandas as pd


FILING_ID_COLUMN = "Job Filing Number"
APPROVAL_DATE_COLUMN = "Approved Date"

# One DOB NOW filing can contain more than one work type. Each entry maps the
# reader-friendly label to both the raw dataset name and the cleaned name used
# by the data-cleaning notebook.
WORK_TYPE_COLUMN_OPTIONS = {
    "Sprinkler": ("Sprinkler (Work Type)", "sprinkler_work_type"),
    "Plumbing": ("Plumbing (Work Type)", "plumbing_work_type"),
    "Stand Pipe": ("Stand Pipe (Work Type)", "stand_pipe_work_type"),
    "Antenna": ("Antenna (Work Type)", "antenna_work_type"),
    "Sign": ("Sign (Work Type)", "sign_work_type"),
    "Curb Cut": ("Curb Cut (Work Type)", "curb_cut_work_type"),
    "Fence": ("Fence (Work Type)", "fence_work_type"),
    "Scaffold": ("Scaffold (Work Type)", "scaffold_work_type"),
    "Shed": ("Shed (Work Type)", "shed_work_type"),
    "Boiler Equipment": (
        "Boiler Equipment (Work Type)",
        "boiler_equipment_work_type",
    ),
    "Earth Work": ("Earth Work (Work Type)", "earth_work_work_type"),
    "Foundation": ("Foundation (Work Type)", "foundation_work_type"),
    "General Construction": (
        "General Construction (Work Type)",
        "general_construction_work_type",
    ),
    "Mechanical Systems": (
        "Mechanical Systems (Work Type)",
        "mechanical_systems_work_type",
    ),
    "Place of Assembly": (
        "Place of Assembly (Work Type)",
        "place_of_assembly_work_type",
    ),
    "Protection Mechanical Methods": (
        "Protection Mechanical Methods (Work Type)",
        "protection_mechanical_methods_work_type",
    ),
    "Sidewalk Shed": (
        "Sidewalk Shed (Work Type)",
        "sidewalk_shed_work_type",
    ),
    "Structural": ("Structural (Work Type)", "structural_work_type"),
    "Support of Excavation": (
        "Support of Excavation (Work Type)",
        "support_of_excavation_work_type",
    ),
    "Temporary Place of Assembly": (
        "Temporary Place of Assembly (Work Type)",
        "temporary_place_of_assembly_work_type",
    ),
    "Green Roof": ("Green Roof (Work Type)", "green_roof_work_type"),
    "Solar": ("Solar (Work Type)", "solar_work_type"),
    "Full Demolition": (
        "Full Demolition (Work Type) ",
        "full_demolition_work_type",
    ),
    "Suspended Scaffold": (
        "Suspended Scaffold (Work Type)",
        "suspended_scaffold_work_type",
    ),
}

TRUE_WORK_TYPE_VALUES = frozenset({"yes", "y", "x", "true", "1"})


def _require_columns(dob_jobs, column_names):
    """Raise a clear error when a required dataset column is unavailable."""

    for column_name in column_names:
        if column_name not in dob_jobs.columns:
            raise KeyError(f"Required column '{column_name}' is missing.")


def _clean_text(series):
    """Trim text and preserve missing or blank values as pandas NA."""

    return series.astype("string").str.strip().replace("", pd.NA)


def _filing_level_data(dob_jobs):
    """Return one representative record per distinct Job Filing Number.

    The most recent Current Status Date is used when that field is available.
    Filing Date and Approved Date use the earliest valid date recorded for a
    filing so repeated work-type rows do not change filing-level KPIs.
    """

    _require_columns(dob_jobs, [FILING_ID_COLUMN])

    data = dob_jobs.copy()
    data["_filing_id"] = _clean_text(data[FILING_ID_COLUMN])
    data = data[data["_filing_id"].notna()].copy()

    if data.empty:
        data["_filing_date"] = pd.Series(dtype="datetime64[ns]")
        data["_approved_date"] = pd.Series(dtype="datetime64[ns]")
        data["_is_approved"] = pd.Series(dtype="bool")
        data["_days_to_approval"] = pd.Series(dtype="float64")
        return data

    data["_row_order"] = range(len(data))

    if "Filing Date" in data.columns:
        data["_filing_date"] = pd.to_datetime(
            data["Filing Date"], format="mixed", errors="coerce"
        )
    else:
        data["_filing_date"] = pd.NaT

    if APPROVAL_DATE_COLUMN in data.columns:
        data["_approved_date"] = pd.to_datetime(
            data[APPROVAL_DATE_COLUMN], format="mixed", errors="coerce"
        )
    else:
        data["_approved_date"] = pd.NaT

    if "Current Status Date" in data.columns:
        data["_current_status_date"] = pd.to_datetime(
            data["Current Status Date"], format="mixed", errors="coerce"
        )
        sort_columns = ["_current_status_date", "_row_order"]
    else:
        sort_columns = ["_row_order"]

    representative = (
        data.sort_values(
            sort_columns,
            kind="stable",
            na_position="first",
        )
        .drop_duplicates("_filing_id", keep="last")
        .set_index("_filing_id")
    )

    filing_dates = data.groupby("_filing_id", sort=False)["_filing_date"].min()
    approved_dates = data.groupby("_filing_id", sort=False)[
        "_approved_date"
    ].min()

    representative["_filing_date"] = filing_dates
    representative["_approved_date"] = approved_dates
    representative["_is_approved"] = representative[
        "_approved_date"
    ].notna()
    representative["_days_to_approval"] = (
        representative["_approved_date"] - representative["_filing_date"]
    ).dt.total_seconds() / 86400

    representative.loc[
        representative["_days_to_approval"] < 0,
        "_days_to_approval",
    ] = float("nan")

    return representative.reset_index()


def calculate_distinct_filing_count(dob_jobs):
    """Count unique, nonblank Job Filing Number values."""

    _require_columns(dob_jobs, [FILING_ID_COLUMN])
    return int(_clean_text(dob_jobs[FILING_ID_COLUMN]).nunique())


def calculate_overview_kpis(dob_jobs):
    """Calculate filing-level dashboard KPIs.

    Official dashboard policy:
    - A filing is one distinct, nonblank Job Filing Number.
    - A filing is approved when it has at least one valid Approved Date.
    - The approval-rate denominator is distinct filings in the active filters.
    """

    _require_columns(
        dob_jobs,
        [FILING_ID_COLUMN, "Filing Status", "Filing Date", APPROVAL_DATE_COLUMN],
    )

    filings = _filing_level_data(dob_jobs)
    total_filings = len(filings)
    approved_count = int(filings["_is_approved"].sum())

    status_counts = (
        _clean_text(filings["Filing Status"])
        .value_counts()
        .to_dict()
    )

    approval_rate_percent = (
        round(approved_count / total_filings * 100, 1)
        if total_filings
        else None
    )

    valid_days = filings["_days_to_approval"].dropna()
    median_processing_days = (
        float(valid_days.median()) if not valid_days.empty else None
    )

    raw_days = (
        filings["_approved_date"] - filings["_filing_date"]
    ).dt.total_seconds().div(86400)

    return {
        "source_row_count": len(dob_jobs),
        "total_filings": total_filings,
        "status_counts": status_counts,
        "approved_count": approved_count,
        "approval_rate_percent": approval_rate_percent,
        "median_processing_days": median_processing_days,
        "filings_with_processing_time": int(len(valid_days)),
        "negative_duration_count": int((raw_days < 0).sum()),
        "excluded_missing_filing_id_rows": int(
            _clean_text(dob_jobs[FILING_ID_COLUMN]).isna().sum()
        ),
    }


def calculate_borough_analysis(dob_jobs):
    """Compare distinct filings and approval results by borough."""

    _require_columns(
        dob_jobs,
        [FILING_ID_COLUMN, "Borough", "Filing Date", APPROVAL_DATE_COLUMN],
    )

    filings = _filing_level_data(dob_jobs)
    filings["Borough"] = _clean_text(filings["Borough"])
    filings = filings[filings["Borough"].notna()].copy()

    output_columns = [
        "Borough",
        "Distinct Filings",
        "Approved Filings",
        "Approval Rate (%)",
        "Median Days to Approval",
        "Share of Selected Filings (%)",
    ]

    if filings.empty:
        return pd.DataFrame(columns=output_columns)

    total_filings = len(filings)
    borough_summary = filings.groupby("Borough").agg(
        **{
            "Distinct Filings": ("_filing_id", "size"),
            "Approved Filings": ("_is_approved", "sum"),
            "Median Days to Approval": ("_days_to_approval", "median"),
        }
    )

    borough_summary["Approved Filings"] = borough_summary[
        "Approved Filings"
    ].astype(int)
    borough_summary["Median Days to Approval"] = borough_summary[
        "Median Days to Approval"
    ].round(1)
    borough_summary["Approval Rate (%)"] = (
        borough_summary["Approved Filings"]
        / borough_summary["Distinct Filings"]
        * 100
    ).round(1)
    borough_summary["Share of Selected Filings (%)"] = (
        borough_summary["Distinct Filings"] / total_filings * 100
    ).round(1)

    return (
        borough_summary.reset_index()[output_columns]
        .sort_values("Distinct Filings", ascending=False)
        .reset_index(drop=True)
    )


def calculate_application_trends(dob_jobs):
    """Calculate monthly distinct filing counts based on Filing Date."""

    _require_columns(dob_jobs, [FILING_ID_COLUMN, "Filing Date"])
    filings = _filing_level_data(dob_jobs)

    monthly_trends = (
        filings.dropna(subset=["_filing_date"])
        .assign(Month=lambda frame: frame["_filing_date"].dt.to_period("M"))
        .groupby("Month", as_index=False)
        .agg(**{"Distinct Filings": ("_filing_id", "size")})
        .sort_values("Month")
    )

    if not monthly_trends.empty:
        monthly_trends["Month"] = monthly_trends["Month"].astype(str)

    return monthly_trends


def calculate_job_type_analysis(dob_jobs):
    """Count distinct filings for each normalized Job Type."""

    _require_columns(dob_jobs, [FILING_ID_COLUMN, "Job Type"])
    filings = _filing_level_data(dob_jobs)
    filings["Job Type"] = _clean_text(filings["Job Type"])
    filings = filings[filings["Job Type"].notna()].copy()

    if filings.empty:
        return pd.DataFrame(columns=["Job Type", "Distinct Filings"])

    return (
        filings["Job Type"]
        .value_counts()
        .rename_axis("Job Type")
        .reset_index(name="Distinct Filings")
        .sort_values("Distinct Filings", ascending=False)
        .reset_index(drop=True)
    )


def calculate_work_type_analysis(dob_jobs):
    """Count distinct filings associated with each Work Type indicator.

    A filing may contain several Work Types, so Work Type percentages are not
    mutually exclusive and are not expected to total 100 percent.
    """

    _require_columns(dob_jobs, [FILING_ID_COLUMN])

    data = dob_jobs.copy()
    data["_filing_id"] = _clean_text(data[FILING_ID_COLUMN])
    data = data[data["_filing_id"].notna()].copy()

    present_columns = []
    for work_type, candidates in WORK_TYPE_COLUMN_OPTIONS.items():
        source_column = next(
            (candidate for candidate in candidates if candidate in data.columns),
            None,
        )
        if source_column is not None:
            present_columns.append((work_type, source_column))

    if not present_columns:
        raise KeyError("No Work Type indicator columns were found.")

    total_filings = data["_filing_id"].nunique()
    rows = []

    for work_type, source_column in present_columns:
        selected = (
            data[source_column]
            .astype("string")
            .str.strip()
            .str.casefold()
            .isin(TRUE_WORK_TYPE_VALUES)
        )
        selected_by_filing = selected.groupby(data["_filing_id"]).any()
        filing_count = int(selected_by_filing.sum())
        share = (
            round(filing_count / total_filings * 100, 1)
            if total_filings
            else 0.0
        )

        rows.append(
            {
                "Work Type": work_type,
                "Distinct Filings": filing_count,
                "Share of Selected Filings (%)": share,
            }
        )

    return (
        pd.DataFrame(rows)
        .sort_values(
            ["Distinct Filings", "Work Type"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )


def calculate_construction_cost_scale(dob_jobs):
    """Calculate construction cost and floor-area statistics."""

    def get_column(data, possible_names):
        for column_name in possible_names:
            if column_name in data.columns:
                return data[column_name]

        raise KeyError(
            f"None of the required columns were found: {possible_names}"
        )

    def prepare_numeric_column(series):
        return pd.to_numeric(series, errors="coerce").dropna()

    def count_iqr_outliers(series):
        if len(series) < 4:
            return 0

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        return int(((series < lower_bound) | (series > upper_bound)).sum())

    cost = prepare_numeric_column(
        get_column(dob_jobs, ["initial_cost", "Initial Cost"])
    )
    floor_area = prepare_numeric_column(
        get_column(
            dob_jobs,
            ["total_construction_floor_area", "Total Construction Floor Area"],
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

def generate_dashboard_insights(
    kpis,
    borough_summary,
    job_type_summary,
    work_type_summary,
    application_trends,
):
    """Generate descriptive insights from the filtered dashboard results."""

    total_filings = int(kpis.get("total_filings", 0) or 0)

    if total_filings == 0:
        return []

    insights = []

    approved_count = int(kpis.get("approved_count", 0) or 0)
    approval_rate = kpis.get("approval_rate_percent")

    if approval_rate is not None and pd.notna(approval_rate):
        insights.append(
            f"{approved_count:,} of {total_filings:,} distinct filings "
            f"have an Approved Date ({approval_rate:.1f}%)."
        )

    median_days = kpis.get("median_processing_days")
    valid_processing_count = int(
        kpis.get("filings_with_processing_time", 0) or 0
    )

    if median_days is not None and pd.notna(median_days):
        coverage = (
            valid_processing_count / total_filings * 100
        )

        insights.append(
            f"The median approval time is {median_days:.1f} days, "
            f"based on {valid_processing_count:,} filings "
            f"({coverage:.1f}% of selected filings)."
        )

    if not borough_summary.empty:
        top_borough = borough_summary.iloc[0]

        insights.append(
            f"{top_borough['Borough']} has the most selected filings "
            f"with {int(top_borough['Distinct Filings']):,}."
        )

    if not job_type_summary.empty:
        top_job_type = job_type_summary.iloc[0]

        insights.append(
            f"{top_job_type['Job Type']} is the most common Job Type "
            f"with {int(top_job_type['Distinct Filings']):,} "
            f"distinct filings."
        )

    active_work_types = work_type_summary[
        work_type_summary["Distinct Filings"] > 0
    ]

    if not active_work_types.empty:
        top_work_type = active_work_types.iloc[0]

        insights.append(
            f"{top_work_type['Work Type']} is the most common Work Type "
            f"with {int(top_work_type['Distinct Filings']):,} "
            f"distinct filings."
        )

    if not application_trends.empty:
        peak_index = application_trends[
            "Distinct Filings"
        ].idxmax()

        peak_month = application_trends.loc[peak_index]

        insights.append(
            f"{peak_month['Month']} has the highest monthly filing "
            f"volume with {int(peak_month['Distinct Filings']):,} "
            f"distinct filings."
        )

    return insights