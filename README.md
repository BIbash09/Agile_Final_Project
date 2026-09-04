# NYC DOB NOW Job Applications Data Cleaning

This project loads, checks, and cleans the supplied NYC DOB NOW job applications dataset in a reproducible Jupyter notebook.

**Author:** Bibash Gautam  
**Contributors:** Atish Gurung, Bishal Dahal, and Milan Lamsal

## Project files

- `DOB_NOW_Data_Loading_and_Cleaning.ipynb` — data loading, inspection, cleaning, and validation steps.
- `data/DOB_NOW_Job_Applications_2024H2_2025.csv.xz.part-*` — 11 ordered parts of one losslessly compressed archive containing the complete source CSV. The original 207 MB CSV exceeds GitHub's 100 MB file limit, and the notebook automatically combines the parts in memory.
- `requirements.txt` — required Python packages.

## Setup and run

```bash
git clone https://github.com/BIbash09/Agile_Final_Project.git
cd Agile_Final_Project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook DOB_NOW_Data_Loading_and_Cleaning.ipynb
```

On Windows, activate the environment with `.venv\Scripts\activate`.

Run the notebook cells from top to bottom. To export the cleaned CSV, change `SAVE_CLEANED_FILE` to `True` in the final section.

The data parts require no manual extraction or joining. Keep all 11 files in the `data` folder and the notebook will load them automatically.
