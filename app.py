import streamlit as st
import pandas as pd
from pathlib import Path
from io import BytesIO

# Page configuration
st.set_page_config(
    page_title="NYC DOB NOW Dashboard",
    page_icon="🏢",
    layout="wide"
)

st.title("🏢 NYC DOB NOW Job Applications Dashboard")
st.write("Interactive dashboard for analyzing NYC DOB NOW job applications.")


# LOAD DATA

@st.cache_data
def load_data():
    data_directory = Path("data")
    data_archive_name = "DOB_NOW_Job_Applications_2024H2_2025.csv.xz"
    data_part_pattern = f"{data_archive_name}.part-*"

    data_part_paths = sorted(
        data_directory.glob(data_part_pattern)
    )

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
        dtype="string"
    )

    for column in ["Filing Date", "Approved Date"]:
        if column in dob_jobs.columns:
            dob_jobs[column] = pd.to_datetime(
                dob_jobs[column],
                format="mixed",
                errors="coerce"
            )

    return dob_jobs

# Load dataset
dob_jobs = load_data()


# SIDEBAR FILTERS — US-07
st.sidebar.header("Dashboard Filters")

# Borough filter
borough_list = sorted(
    dob_jobs["Borough"].dropna().unique().tolist()
)

selected_borough = st.sidebar.multiselect(
    "Select Borough",
    options=borough_list,
    default=borough_list
)

# Job Type filter
job_type_list = sorted(
    dob_jobs["Job Type"].dropna().unique().tolist()
)

selected_job_type = st.sidebar.multiselect(
    "Select Job Type",
    options=job_type_list,
    default=job_type_list
)

# Filing Status filter
filing_status_list = sorted(
    dob_jobs["Filing Status"].dropna().unique().tolist()
)

selected_filing_status = st.sidebar.multiselect(
    "Select Filing Status",
    options=filing_status_list,
    default=filing_status_list
)

# Apply all selected filters
filtered_data = dob_jobs[
    dob_jobs["Borough"].isin(selected_borough)
    & dob_jobs["Job Type"].isin(selected_job_type)
    & dob_jobs["Filing Status"].isin(selected_filing_status)
]


from analysis import calculate_overview_kpis, calculate_application_trends, calculate_job_type_analysis, calculate_borough_analysis

kpis = calculate_overview_kpis(filtered_data)

st.header("Application Overview KPIs")
col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Applications", f"{kpis['total_filings']:,}")
col2.metric("Approved", f"{kpis['approved_count']:,}")

rate = kpis["approval_rate_percent"]
col3.metric("Approval Rate", "n/a" if rate is None else f"{rate}%")

days = kpis["median_processing_days"]
col4.metric(
    "Median Days to Approval",
    "n/a" if pd.isna(days) else f"{days:.1f}"
)



# DATA PREVIEW
st.header("Application Status Analysis")
st.write("This chart shows the number of applications for each filing status.")

status_counts = (
    filtered_data["Filing Status"]
    .value_counts()
    .head(10)
)

st.bar_chart(status_counts)

# Application Trends Over Time
st.header("Application Trends Over Time")

st.write(
    "This chart shows the number of applications submitted each month."
)

application_trends = calculate_application_trends(filtered_data)

if not application_trends.empty:
    st.line_chart(
        application_trends.set_index("Month")["Applications"]
    )
else:
    st.info(
        "No application trend data is available for the selected borough(s)."
    )


# BOROUGH APPLICATION ANALYSIS (US-05)

st.header("Borough Application Analysis")

st.write(
    "This section compares filings, approvals, approval rate, and "
    "median processing time across NYC boroughs."
)

borough_summary = calculate_borough_analysis(filtered_data)

if not borough_summary.empty:
    applications_by_borough = borough_summary.set_index("Borough")[
        "Applications"
    ]

    st.subheader("Applications by Borough")
    st.bar_chart(applications_by_borough)

    st.subheader("Borough Comparison")
    st.dataframe(
        borough_summary.style.format(
            {
                "Approval Rate (%)": "{:.1f}",
                "Median Days to Approval": "{:.1f}",
                "Share of Applications (%)": "{:.1f}",
            },
            na_rep="n/a"
        ),
        use_container_width=True
    )
else:
    st.info(
        "No borough data is available for the current selection."
    )


# DATASET PREVIEW

st.header("Dataset Preview")

st.dataframe(
    filtered_data.head(10),
    use_container_width=True
)


# DATASET OVERVIEW

st.header("Dataset Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Total Rows", f"{len(filtered_data):,}")
col2.metric("Total Columns", len(filtered_data.columns))
col3.metric("Missing Values", f"{filtered_data.isna().sum().sum():,}")



# US-06 — Job Type Analysis

st.header("Job Type Analysis")

st.write(
    "This chart shows the number of applications for each job type."
)

job_type_analysis = calculate_job_type_analysis(filtered_data)

if not job_type_analysis.empty:

    st.bar_chart(
        job_type_analysis.set_index("Job Type")["Applications"]
    )

    st.subheader("Job Type Summary")

    st.dataframe(
        job_type_analysis,
        use_container_width=True
    )

else:

    st.info(
        "No job type data is available for the selected borough(s)."
    )