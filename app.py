"""Streamlit dashboard for the NYC DOB NOW project dataset."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from analysis import (
    calculate_application_trends,
    calculate_borough_analysis,
    calculate_construction_cost_scale,
    calculate_distinct_filing_count,
    calculate_job_type_analysis,
    calculate_overview_kpis,
    calculate_work_type_analysis,
)


st.set_page_config(
    page_title="NYC DOB NOW Dashboard",
    page_icon="🏢",
    layout="wide",
)

st.title("🏢 NYC DOB NOW Job Applications Dashboard")
st.write("Interactive dashboard for analyzing NYC DOB NOW job filings.")


@st.cache_data
def load_data():
    """Reassemble and load the losslessly compressed project dataset."""

    data_directory = Path("data")
    data_archive_name = "DOB_NOW_Job_Applications_2024H2_2025.csv.xz"
    data_part_pattern = f"{data_archive_name}.part-*"
    data_part_paths = sorted(data_directory.glob(data_part_pattern))

    if not data_part_paths:
        raise FileNotFoundError(
            "No DOB NOW dataset parts were found in the data folder."
        )

    compressed_archive = BytesIO()
    for data_part_path in data_part_paths:
        compressed_archive.write(data_part_path.read_bytes())
    compressed_archive.seek(0)

    dob_jobs = pd.read_csv(
        compressed_archive,
        compression="xz",
        dtype="string",
    )

    for column in ["Filing Date", "Approved Date", "Current Status Date"]:
        if column in dob_jobs.columns:
            dob_jobs[column] = pd.to_datetime(
                dob_jobs[column],
                format="mixed",
                errors="coerce",
            )

    return dob_jobs


def _filter_options(series):
    """Return clean and sorted text choices for a sidebar filter."""

    return sorted(
        series.astype("string").str.strip().replace("", pd.NA).dropna().unique()
    )


def _normalized_text(series):
    return series.astype("string").str.strip().replace("", pd.NA)


def _format_number(value, prefix="", decimals=0):
    if pd.isna(value):
        return "n/a"
    return f"{prefix}{value:,.{decimals}f}"


dob_jobs = load_data()


# SIDEBAR FILTERS — US-07
st.sidebar.header("Dashboard Filters")

borough_list = _filter_options(dob_jobs["Borough"])
selected_borough = st.sidebar.multiselect(
    "Select Borough",
    options=borough_list,
    default=borough_list,
)

job_type_list = _filter_options(dob_jobs["Job Type"])
selected_job_type = st.sidebar.multiselect(
    "Select Job Type",
    options=job_type_list,
    default=job_type_list,
)

filing_status_list = _filter_options(dob_jobs["Filing Status"])
selected_filing_status = st.sidebar.multiselect(
    "Select Filing Status",
    options=filing_status_list,
    default=filing_status_list,
)

filtered_data = dob_jobs[
    _normalized_text(dob_jobs["Borough"]).isin(selected_borough)
    & _normalized_text(dob_jobs["Job Type"]).isin(selected_job_type)
    & _normalized_text(dob_jobs["Filing Status"]).isin(selected_filing_status)
].copy()


# APPLICATION OVERVIEW
kpis = calculate_overview_kpis(filtered_data)

st.header("Application Overview KPIs")
st.caption(
    "Counts use distinct Job Filing Number values within the current filters. "
    "A filing is approved when it has a valid Approved Date."
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Distinct Job Filings", f"{kpis['total_filings']:,}")
col2.metric("Filings with Approved Date", f"{kpis['approved_count']:,}")

rate = kpis["approval_rate_percent"]
col3.metric(
    "Approval Rate Within Filters",
    "n/a" if rate is None else f"{rate}%",
)

days = kpis["median_processing_days"]
col4.metric(
    "Median Days to Approval",
    "n/a" if pd.isna(days) else f"{days:.1f}",
)


# APPLICATION STATUS ANALYSIS
st.header("Top 10 Filing Statuses")
st.write(
    "This chart shows up to ten filing statuses with the most distinct job "
    "filings in the current filters."
)

status_counts = pd.Series(kpis["status_counts"], dtype="int64").head(10)
if not status_counts.empty:
    st.bar_chart(status_counts)
else:
    st.info("No filing status data is available for the selected filters.")


# APPLICATION TRENDS OVER TIME — US-04
st.header("Application Trends Over Time")
st.write("This chart shows distinct job filings submitted each month.")

application_trends = calculate_application_trends(filtered_data)
if not application_trends.empty:
    st.line_chart(
        application_trends.set_index("Month")["Distinct Filings"]
    )
else:
    st.info("No application trend data is available for the selected filters.")


# BOROUGH APPLICATION ANALYSIS — US-05
st.header("Borough Application Analysis")
st.write(
    "This section compares distinct filings, approval results, and median "
    "processing time across NYC boroughs within the current filters."
)

borough_summary = calculate_borough_analysis(filtered_data)
if not borough_summary.empty:
    st.subheader("Distinct Filings by Borough")
    st.bar_chart(
        borough_summary.set_index("Borough")["Distinct Filings"]
    )

    st.subheader("Borough Comparison")
    st.dataframe(
        borough_summary.style.format(
            {
                "Approval Rate (%)": "{:.1f}",
                "Median Days to Approval": "{:.1f}",
                "Share of Selected Filings (%)": "{:.1f}",
            },
            na_rep="n/a",
        ),
        use_container_width=True,
    )
else:
    st.info("No borough data is available for the selected filters.")


# DATASET PREVIEW
st.header("Dataset Preview")
st.dataframe(filtered_data.head(10), use_container_width=True)

st.header("Dataset Overview")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Source Rows", f"{len(filtered_data):,}")
col2.metric(
    "Distinct Job Filings",
    f"{calculate_distinct_filing_count(filtered_data):,}",
)
col3.metric("Total Columns", len(filtered_data.columns))
col4.metric("Missing Values", f"{filtered_data.isna().sum().sum():,}")


# JOB TYPE ANALYSIS — US-06
st.header("Job Type Analysis")
st.write("This chart shows distinct filings for each normalized job type.")

job_type_summary = calculate_job_type_analysis(filtered_data)
if not job_type_summary.empty:
    st.bar_chart(
        job_type_summary.set_index("Job Type")["Distinct Filings"]
    )
    st.subheader("Job Type Summary")
    st.dataframe(job_type_summary, use_container_width=True)
else:
    st.info("No job type data is available for the selected filters.")


# WORK TYPE ANALYSIS — US-09
st.header("Work Type Analysis")
st.write(
    "This section compares the construction disciplines selected within each "
    "job filing."
)

work_type_summary = calculate_work_type_analysis(filtered_data)
active_work_types = work_type_summary[
    work_type_summary["Distinct Filings"] > 0
]

if not active_work_types.empty:
    top_work_type = active_work_types.iloc[0]
    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("Active Work Types", len(active_work_types))
    metric2.metric("Most Common Work Type", top_work_type["Work Type"])
    metric3.metric(
        "Filings with Top Work Type",
        f"{top_work_type['Distinct Filings']:,}",
    )

    st.subheader("Top 10 Work Types by Distinct Filings")
    st.bar_chart(
        active_work_types.head(10).set_index("Work Type")["Distinct Filings"]
    )

    st.subheader("Work Type Summary")
    st.dataframe(
        work_type_summary.style.format(
            {"Share of Selected Filings (%)": "{:.1f}"}
        ),
        use_container_width=True,
    )
    st.caption(
        "Work Type counts use distinct Job Filing Number values within the "
        "current filters. A filing can contain multiple Work Types, so the "
        "percentages are not expected to total 100%."
    )
else:
    st.info("No active Work Type data is available for the selected filters.")


# CONSTRUCTION COST AND SCALE ANALYSIS — US-08
st.header("Construction Cost and Scale Analysis")
st.write(
    "This section analyzes construction costs and total construction floor "
    "area, including average, median, and extreme values."
)

construction_summary = calculate_construction_cost_scale(filtered_data)
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Average Construction Cost",
    _format_number(construction_summary["cost_average"], prefix="$"),
)
col2.metric(
    "Median Construction Cost",
    _format_number(construction_summary["cost_median"], prefix="$"),
)
col3.metric(
    "Average Floor Area",
    _format_number(construction_summary["floor_area_average"]),
)
col4.metric(
    "Median Floor Area",
    _format_number(construction_summary["floor_area_median"]),
)

st.subheader("Extreme Value Summary")
outlier_col1, outlier_col2 = st.columns(2)
outlier_col1.metric(
    "Construction Cost Outliers",
    f"{construction_summary['cost_outlier_count']:,}",
)
outlier_col2.metric(
    "Floor Area Outliers",
    f"{construction_summary['floor_area_outlier_count']:,}",
)

st.subheader("Construction Cost Analysis")
cost_data = pd.to_numeric(filtered_data["Initial Cost"], errors="coerce")
cost_data = cost_data[cost_data.notna() & (cost_data >= 0)]

if not cost_data.empty:
    cost_distribution = pd.cut(
        cost_data,
        bins=[-1, 10000, 50000, 100000, 500000, 1000000, float("inf")],
        labels=[
            "$0–$10K",
            "$10K–$50K",
            "$50K–$100K",
            "$100K–$500K",
            "$500K–$1M",
            "$1M+",
        ],
    ).value_counts().sort_index()
    st.bar_chart(cost_distribution)
else:
    st.info("No construction cost data is available for the selected filters.")

st.subheader("Construction Floor Area Analysis")
floor_area_data = pd.to_numeric(
    filtered_data["Total Construction Floor Area"], errors="coerce"
)
floor_area_data = floor_area_data[
    floor_area_data.notna() & (floor_area_data >= 0)
]

if not floor_area_data.empty:
    floor_area_distribution = pd.cut(
        floor_area_data,
        bins=[-1, 500, 1000, 2500, 5000, 10000, 50000, float("inf")],
        labels=[
            "0–500 sq ft",
            "500–1K sq ft",
            "1K–2.5K sq ft",
            "2.5K–5K sq ft",
            "5K–10K sq ft",
            "10K–50K sq ft",
            "50K+ sq ft",
        ],
    ).value_counts().sort_index()
    st.bar_chart(floor_area_distribution)
else:
    st.info("No construction floor area data is available for the selected filters.")
