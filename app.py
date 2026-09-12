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


# Analysis functions
from analysis import (
    calculate_overview_kpis,
    calculate_application_trends,
    calculate_job_type_analysis,
    calculate_borough_analysis,
    calculate_construction_cost_scale,
    calculate_building_dwelling_changes,
    calculate_processing_duration,
    calculate_processing_performance_by_borough,
     prepare_geographic_application_map,
     generate_dashboard_insights,
)

# Calculate these results once and reuse them throughout the dashboard.
kpis = calculate_overview_kpis(filtered_data)

application_trends = calculate_application_trends(
    filtered_data
)

borough_summary = calculate_borough_analysis(
    filtered_data
)

job_type_summary = calculate_job_type_analysis(
    filtered_data
)

work_type_summary = calculate_work_type_analysis(
    filtered_data
)

dashboard_insights = generate_dashboard_insights(
    kpis=kpis,
    borough_summary=borough_summary,
    job_type_summary=job_type_summary,
    work_type_summary=work_type_summary,
    application_trends=application_trends,
)

st.header("Dashboard Insights")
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

st.subheader("Key Insights")

if dashboard_insights:
    insight_list = "\n".join(
        f"- {insight}"
        for insight in dashboard_insights
    )

    st.markdown(insight_list)
else:
    st.info(
        "No insights are available for the selected filters."
    )

st.caption(
    "Insights are descriptive and reflect the active dashboard "
    "filters. They do not establish why a pattern occurred."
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
    st.info("No construction floor area data is available.")


# US-09 — Building and Dwelling Unit Changes

st.header("Building and Dwelling Unit Changes")

st.write(
    "This section compares proposed and existing dwelling units, stories, "
    "and building height to show how the selected applications change "
    "the city's building stock. New-building applications with a blank "
    "existing unit count are treated as zero existing units."
)

building_changes = calculate_building_dwelling_changes(filtered_data)

# Summary Metrics

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Net Dwelling Unit Change",
    f"{building_changes['net_dwelling_unit_change']:+,}"
)

col2.metric(
    "Units Added",
    f"{building_changes['units_added']:,}"
)

col3.metric(
    "Units Removed",
    f"{building_changes['units_removed']:,}"
)

col4.metric(
    "Applications with Unit Changes",
    f"{building_changes['applications_with_unit_increase'] + building_changes['applications_with_unit_decrease']:,}"
)

# Dwelling Unit Change Types

st.subheader("Dwelling Unit Change Types")

st.write(
    "This chart counts applications that increase, decrease, or keep "
    "the number of dwelling units unchanged."
)

change_type_summary = building_changes["change_type_summary"]

st.bar_chart(
    change_type_summary.set_index("Dwelling Unit Change")["Applications"]
)

st.dataframe(
    change_type_summary,
    use_container_width=True
)

# Borough Dwelling Unit Changes

st.subheader("Net Dwelling Units by Borough")

borough_unit_summary = building_changes["borough_summary"]

if not borough_unit_summary.empty:

    st.bar_chart(
        borough_unit_summary.set_index("Borough")["Net Dwelling Units"]
    )

    st.dataframe(
        borough_unit_summary.style.format(
            {
                "Median Unit Change": "{:.1f}",
            },
            na_rep="n/a"
        ),
        use_container_width=True
    )

else:
    st.info(
        "No borough dwelling unit data is available for the current selection."
    )

# Building Scale Changes

st.subheader("Building Scale Changes")

scale_col1, scale_col2 = st.columns(2)

story_changes = building_changes["story_change_count"]

scale_col1.metric(
    "Applications Changing Stories",
    "n/a" if story_changes is None else f"{story_changes:,}"
)

height_changes = building_changes["height_change_count"]

scale_col2.metric(
    "Applications Changing Height",
    "n/a" if height_changes is None else f"{height_changes:,}"
)


# US-11 — Application Processing Duration

st.header("Application Processing Duration")

st.write(
    "This section analyzes how long applications take from filing to approval."
)

processing_duration = calculate_processing_duration(filtered_data)

if not processing_duration.empty:

    # Processing duration metrics
    average_days = processing_duration["Processing Days"].mean()
    median_days = processing_duration["Processing Days"].median()
    minimum_days = processing_duration["Processing Days"].min()
    maximum_days = processing_duration["Processing Days"].max()

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Valid Applications",
        f"{len(processing_duration):,}"
    )

    col2.metric(
        "Average Days",
        f"{average_days:.1f}"
    )

    col3.metric(
        "Median Days",
        f"{median_days:.1f}"
    )

    col4.metric(
        "Minimum Days",
        f"{minimum_days:.1f}"
    )

    col5.metric(
        "Maximum Days",
        f"{maximum_days:.1f}"
    )




else:
 st.info(
        "No valid processing-duration data is available for the current selection."
    )


st.subheader("Processing Duration Distribution")

duration_data = processing_duration.copy()

duration_data["Duration Range"] = pd.cut(
    duration_data["Processing Days"],
    bins=[0, 10, 30, 60, 90, 180, 365, float("inf")],
    labels=[
        "0–10 days",
        "11–30 days",
        "31–60 days",
        "61–90 days",
        "91–180 days",
        "181–365 days",
        "365+ days",
    ],
    include_lowest=True
)

duration_distribution = (
    duration_data["Duration Range"]
    .value_counts()
    .sort_index()
)

st.bar_chart(duration_distribution)


# US-12 — Processing Performance by Borough

st.header("Processing Performance by Borough")

st.write(
    "This section compares application processing duration across NYC boroughs, "
    "including average, median, minimum, and maximum days to approval, and the "
    "number of applications that exceed the citywide median processing time."
)

borough_performance = calculate_processing_performance_by_borough(filtered_data)

if not borough_performance.empty:

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Boroughs Compared",
        f"{len(borough_performance)}"
    )

    col2.metric(
        "Total Valid Applications",
        f"{borough_performance['Applications'].sum():,}"
    )

    fastest_borough = borough_performance.sort_values(
        "Median Days", ascending=True
    ).iloc[0]

    col3.metric(
        "Fastest Borough (Median)",
        f"{fastest_borough['Borough']} "
        f"({fastest_borough['Median Days']:.1f} days)"
    )

    slowest_borough = borough_performance.iloc[0]

    col4.metric(
        "Slowest Borough (Median)",
        f"{slowest_borough['Borough']} "
        f"({slowest_borough['Median Days']:.1f} days)"
    )

    # Median Days by Borough chart
    st.subheader("Median Processing Days by Borough")

    st.bar_chart(
        borough_performance.set_index("Borough")["Median Days"]
    )

    # Above Citywide Median chart
    st.subheader("Applications Above Citywide Median by Borough")

    st.bar_chart(
        borough_performance.set_index("Borough")[
            "Above Citywide Median"
        ]
    )

    # Detailed table
    st.subheader("Borough Processing Performance Comparison")

    st.dataframe(
        borough_performance.style.format(
            {
                "Average Days": "{:.1f}",
                "Median Days": "{:.1f}",
                "Minimum Days": "{:.1f}",
                "Maximum Days": "{:.1f}",
            },
            na_rep="n/a"
        ),
        use_container_width=True
    )

else:
    st.info(
        "No borough processing performance data is available for the current selection."
    )

# US-13 — Geographic Application Map

st.header("Geographic Application Map")

st.write(
    "This map shows the geographic distribution of NYC DOB NOW "
    "job applications based on available latitude and longitude coordinates."
)

geographic_data = prepare_geographic_application_map(filtered_data)

if not geographic_data.empty:

    map_data = geographic_data[
        ["Latitude", "Longitude"]
    ].copy()

    st.map(
        map_data,
        latitude="Latitude",
        longitude="Longitude"
    )

    st.write(
        f"Showing {len(geographic_data):,} applications "
        "with valid geographic coordinates."
    )

else:
    st.info(
        "No geographic application data is available "
        "for the current selection."
    )
