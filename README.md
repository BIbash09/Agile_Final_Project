# NYC DOB NOW Job Applications Dashboard

This project analyzes the NYC DOB NOW Job Applications dataset using Python, pandas, Jupyter Notebook, and Streamlit. It includes data loading and cleaning, summary KPIs, charts, and interactive dashboard filters.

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
- Preview the filtered dataset and its basic information.

## Project files

- `app.py` — Streamlit dashboard.
- `analysis.py` — reusable analysis functions.
- `DOB_NOW_Data_Loading_and_Cleaning.ipynb` — data loading, cleaning, and validation.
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

Clone the repository and open its folder:

```bash
git clone https://github.com/BIbash09/Agile_Final_Project.git
cd Agile_Final_Project
```

Create a virtual environment:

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

Streamlit will open the dashboard in your web browser. Use the sidebar to filter the results by Borough, Job Type, and Filing Status.

## Run the notebooks

Start Jupyter Notebook:

```bash
jupyter notebook
```

Open a notebook and run its cells from top to bottom.

## Dataset storage

This repository uses the complete dataset provided for the project: **236,544 rows and 95 columns**. The original CSV is about 200 MB, which is larger than GitHub's normal 100 MB file limit.

The CSV was compressed using the lossless XZ format and divided into 11 ordered parts in the `data` folder. Lossless compression reduces the file size without removing or changing any rows, columns, or values. The dashboard and notebooks automatically join the parts in memory and load the full dataset, so no manual extraction is required.

Keep all 11 dataset parts in the `data` folder.
