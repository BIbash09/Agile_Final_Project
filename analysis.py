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
