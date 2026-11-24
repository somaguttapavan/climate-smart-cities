# Wildfire Spread & Risk Mapping System

A local, modular Streamlit application for exploring **historical USDA Forest Service FPA FOD fire reports**, estimating reported fire-size severity conditional on an incident, logging scenarios, and visualizing a clearly labeled user-input spread ellipse.

> **Scope:** This project does not calculate wildfire ignition probability or operational community risk. Its classifier predicts final reported fire-size severity only after a fire has been reported, using location, state, and calendar features. Its spread visualization is a user-input geometric scenario, not a physical fire behavior model. It is not an emergency warning system.

## Included dataset

The project includes official FPA FOD 7th Edition incident records for calendar years 2020–2024, collected from the USDA Forest Service public feature service. Source counts are checked during collection and saved in adjacent `*.metadata.json` files. The combined cleaned table contains 423,901 reports. FPA FOD contains reported incidents, not confirmed no-fire samples or detailed fire progression. It does not provide the weather, FRP, slope, or vegetation values needed to model ignition probability or validated spread. The preprocessing and EDA reports document these limits.

Primary sources:

- FPA FOD catalog: https://www.fs.usda.gov/rds/archive/catalog/RDS-2013-0009.7
- Public feature service: https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_FireOccurrenceCurrentEdition_01/MapServer/0
- Environmental data research and access notes: `data/reports/phase_2_dataset_research.md`

### India satellite detections

The Historical Explorer includes India state-by-season satellite detection counts for 2020–2024, derived from NASA FIRMS and published by [Reclaim Chennai](https://github.com/reclaimchennai/stubble-fire-watch). The bundled `data/processed/india_seasonal_detection_counts.csv` has 1,282 state/year/season/sensor rows representing 3,130,599 satellite detections. Pakistan rows are excluded. These are aggregated thermal-anomaly observations, not unique incidents or fire perimeters; the source geographic bounding box also covers Pakistan. Source details and caveats are in `data/raw/india_seasonal_detection_counts.metadata.json`.

The Historical Explorer also supports India point exports from the [Forest Survey of India historical archive](https://fsiforestfire.gov.in/ArchivalData/Search) and [NASA FIRMS archive](https://firms.modaps.eosdis.nasa.gov/download/). Export a CSV from the source portal, then import it with:

```powershell
python -m src.data_collection.import_india_detections path\to\official_india_fire_export.csv --source "FSI archive"
```

The importer checks coordinates against India's approximate geographic bounds, parses detection dates, and writes `data/processed/india_fire_detections_clean.csv` plus provenance to `data/raw/india_fire_detections.metadata.json`. Required columns are latitude, longitude, and a date (`acq_date`/`date`/`fire_date`/`detection_date`); common FIRMS aliases are supported. FSI provides archive searches from 2004-12-01 through 2025-06-30. Bhuvan's fire download is for active agricultural-fire monitoring during specified crop seasons; it should not be described as a complete all-season forest-fire archive.

India counts and optional point exports appear as separate India views and are not combined with U.S. incident counts or passed through the U.S.-trained severity model. Satellite detections are thermal-anomaly observations: repeated detections may be from the same event, and points are not perimeters or confirmed unique incidents. The India state/season charts use the bundled data; the point map appears after importing a source CSV.

## Project layout

```text
app.py                         Streamlit home dashboard
app_pages/                     Historical map, scenarios, spread, model, data pages
config.py                      Environment configuration
data/raw/                      Original source extracts, metadata, and checksums/counts
data/processed/                Cleaned U.S. reports and optional India detections
data/reports/                  Acquisition, quality, EDA, and evaluation reports
models/                        Trained classifier and exploratory preprocessor
src/data_collection/            USDA FPA FOD collector
src/preprocessing/             Cleaning and feature preparation
src/eda/                        Data and visualization reports
src/training/                   Chronological training/model comparison
src/prediction/                 Validated inference service
src/database/                   SQLAlchemy SQLite/PostgreSQL persistence
src/spread/                     User-driven illustrative ellipse
tests/                          Unit and integration tests
```

## Run from VS Code on Windows

Open this folder in VS Code. Use Python 3.11 or 3.12 and select `.venv\Scripts\python.exe` via **Python: Select Interpreter**. In the VS Code PowerShell terminal, run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again. Windows with a different Python version can use `py -m venv .venv`.

The ZIP includes the collected data, cleaned data, trained artifact, and reports, so the app can launch without network access after dependencies are installed:

```powershell
streamlit run app.py
```

Streamlit opens the home dashboard. Use the left navigation to open **Historical Explorer**, **Severity Scenario**, **Spread Scenario**, **Model Performance**, and **Data Management**.

Initialize the default local database at any time with:

```powershell
python -m src.database.init_db
```

## Rebuild the data and model

To download or refresh source data (network access required):

```powershell
python -m src.data_collection.download_fpa_fod --year 2020
python -m src.data_collection.download_fpa_fod --year 2021
python -m src.data_collection.download_fpa_fod --year 2022
python -m src.data_collection.download_fpa_fod --year 2023
python -m src.data_collection.download_fpa_fod --year 2024
```

Clean all yearly CSV files in `data/raw/`, then fit the final model:

```powershell
python -m src.preprocessing.cleaning --input data\raw --output data\processed\fpa_fod_2020_2024_clean.csv --report data\reports\phase_3_preprocessing_quality.json --model models\exploratory_preprocessor.joblib
python -m src.training.train_severity
python -m pytest -q
```

The target bands are Low (0–9.9 acres), Moderate (10–99.9), High (100–999.9), and Extreme (1,000+). Model selection uses the 2023 validation year; the selected estimator is refit on 2020–2023 and evaluated once on 2024. All transformations are fitted inside each training pipeline. Model metrics are in `data/reports/phase_5_model_evaluation.json`. Results describe past reported event severity and are not risk probabilities.

Latest saved evaluation: random forest selected by 2023 macro F1 (0.331); 2024 test accuracy 0.848, balanced accuracy 0.336, macro F1 0.346, and macro one-vs-rest ROC-AUC 0.761. The test set has 623 Extreme records out of 87,708; Extreme recall is 7.9% and High recall is 8.1%. The high accuracy is dominated by Low-class records. These minority-class results make the model unsuitable for operational use.

## PostgreSQL (optional)

SQLite is the zero-configuration local default and is stored at `data/wildfire.db`. To use PostgreSQL, install PostgreSQL, open **SQL Shell (psql)** or `psql`, then create the database:

```sql
CREATE DATABASE wildfire_risk_db;
```

Set `DATABASE_URL` in `.env` using your own local username/password, for example:

```dotenv
DATABASE_URL=postgresql+psycopg://postgres:YOUR_LOCAL_PASSWORD@localhost:5432/wildfire_risk_db
```

Never commit `.env`. Click **Initialize local database tables** on the Data Management page; SQLAlchemy creates observations, risk predictions, spread estimations, training history, and dataset history tables. The app logs scenario predictions to `risk_predictions`. Environmental observation tables remain empty unless separately populated.

## Interpret the pages

- **Home dashboard / Historical Explorer:** actual source coordinates, event records, trends, and size class. Points are origins, not perimeters or risk areas.
- **Severity Scenario:** a historical classifier conditional on a reported incident. Inputs do not include weather or fuels.
- **Spread Scenario:** ellipse geometry based on user-specified rate, duration, and wind. It is not trained or validated for real fire spread.
- **Model Performance:** 2024 held-out classification metrics and validation comparison.
- **Data Management:** inspect CSVs (first 10,000 rows) and view/write the local prediction log.

No live fire feed is included. Environmental covariates, no-fire labels, fire perimeters, time-sequenced progression, and validated physical spread data were not fabricated or inferred.

## Tests and reports

Run `python -m pytest -q`. Test output is saved as `data/reports/phase_10_test_results.txt`. The artifacts in `data/reports/` are the acquisition and processing audit trail, model comparison and held-out evaluation, and test report.

After updating project files, recreate the distributable ZIP from the project root with `python scripts/package_project.py`. The exporter writes `wildfire_spread_risk_mapping.zip` beside the project folder and refreshes a file-by-file SHA-256 manifest. It excludes `.venv`, caches, bytecode, and `.env`.
