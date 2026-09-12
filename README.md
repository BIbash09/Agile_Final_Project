# NYC DOB NOW Job Applications Dashboard

This project analyzes NYC DOB NOW job application filings using Python, pandas,
Jupyter Notebook, and Streamlit. It uses the complete project dataset and
provides interactive summaries for filing activity, approval timing, boroughs,
job types, work types, and construction scale.

**Authors:** Bibash Gautam, Atish Gurung, Bishal Dahal, and Milan Lamsal

## Main features

- Load and clean the complete original dataset.
- Display total applications, approved applications, approval rate, and median approval time.
- Analyze applications by filing status.
- Show monthly application trends.
- Compare applications and approval results across NYC boroughs.
- Analyze the number of applications by job type.
- Analyze construction costs and total construction floor area.
- Analyze building and dwelling unit changes, including net units added or removed, changes by borough, and story and height changes.
- Analyze application processing duration, including average, median, minimum, and maximum days to approval.
- Compare processing performance across boroughs, including median days, range, and applications exceeding the citywide median.
- Filter the dashboard by Borough, Job Type, and Filing Status.
- Preview filtered source rows and basic dataset information.
- Generate a filter-aware dashboard summary and descriptive key insights.

## Metric definitions

The dashboard uses the following definitions consistently:

- **Distinct Job Filings:** the number of unique, nonblank `Job Filing Number`
  values. The dataset has 236,544 source rows but 236,492 distinct filing
  numbers, so source-row counts are shown separately when needed.
- **Approved Filings:** distinct filing numbers with at least one valid
  `Approved Date`. Filing Status text is not used to decide whether a filing is
  approved.
- **Approval Rate:** approved distinct filings divided by all distinct filings
  within the active dashboard filters.
- **Work Type Filings:** distinct filing numbers whose Work Type indicator is
  `YES`. One filing can contain more than one Work Type, so Work Type
  percentages do not need to add to 100%.

These choices follow the dataset structure: `Job Filing Number` identifies the
filing, while Work Type is represented by multiple yes/no indicator columns.
The official source is the [NYC Open Data DOB NOW: Build – Job Application
Filings dataset](https://data.cityofnewyork.us/d/w9ak-ipjd).

## Project files

- `app.py` — Streamlit dashboard.
- `analysis.py` — reusable filing-level analysis functions.
- `DOB_NOW_Data_Loading_and_Cleaning.ipynb` — data loading, cleaning, and
  validation.
- `KPI_Overview.ipynb` — application overview KPI analysis.
- `Borough_Application_Analysis.ipynb` — borough-level analysis and charts.
- `Building_and_Dwelling_Unit_Changes.ipynb` — building and dwelling unit change analysis.
- `test_job_type_analysis.py` — tests for the job-type analysis function.
- `test_construction_cost_scale.py` — tests for the construction cost and scale analysis function.
- `test_building_dwelling_changes.py` — tests for the building and dwelling unit changes function.
- `test_processing_duration.py` — tests for the processing duration function.
- `test_processing_performance_by_borough.py` — tests for the processing performance by borough function.
- `data/` — 11 parts of the losslessly compressed source dataset.
- `requirements.txt` — required Python packages.

## Environment setup

Clone the repository and enter the project folder:

```bash
git clone https://github.com/BIbash09/Agile_Final_Project.git
cd Agile_Final_Project
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows, activate it with:

```powershell
.venv\Scripts\activate
```

Install the required packages:

```bash
python -m pip install -r requirements.txt
```

## Run the dashboard

```bash
streamlit run app.py
```

Use the sidebar to filter the results by Borough, Job Type, and Filing Status.

## Run the tests

```bash
python -m pytest -q
```

## Run the notebooks

```bash
jupyter notebook
```

Open a notebook and run its cells from top to bottom.

## Dataset storage

The repository uses the complete project dataset: **236,544 source rows and 95
columns**. The original CSV is about 200 MB, which is larger than GitHub's
normal 100 MB single-file limit.

The CSV was compressed using the lossless XZ format and divided into 11 ordered
parts in the `data` folder. Lossless compression reduces file size without
removing or changing rows, columns, or values. The dashboard and notebooks join
the parts in memory and load the complete dataset automatically.

Keep all 11 dataset parts in the `data` folder.
