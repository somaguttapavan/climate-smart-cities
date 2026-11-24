# Climate & Smart Cities — combined dashboard

One Streamlit application that brings together two completed, real-data
projects:

1. **Urban Traffic Flow & Congestion Forecasting** (`traffic/`)
   - Bangalore, India: 8 real areas with real OSM coordinates and a separate,
     honestly labelled **next recorded day** speed model (the source CSV is
     daily-only).
   - Los Angeles (METR-LA): 207 sensors, an LSTM **+30 / +60 minute** speed
     forecast, PostgreSQL storage and measured baselines.
2. **Wildfire Spread & Risk Mapping** (`wildfire/`)
   - USDA Forest Service FPA FOD 2020–2024 (423,901 real incident reports) and
     NASA FIRMS-derived India state/season detection counts (1,282 rows,
     3,130,599 detections).
   - A reported-incident severity classifier, a clearly labelled user-input
     spread ellipse, model performance and data management.

The default page is `00_Main_Home.py`: a launcher showing both projects and the
models trained in them, with clickable links into each project.

## Folder map

| Path | What it is |
|---|---|
| `streamlit_app.py` | Combined router — **run this file** |
| `00_Main_Home.py` | Default landing page (project launcher) |
| `.vscode/` | VS Code F5 launch config and run task |
| `traffic/` | Complete traffic project (data, models, backend, 15 pages, tests) |
| `wildfire/` | Complete wildfire project (data, model, backend, 7 pages, tests) |
| `requirements.txt` | Union of both projects' verified dependencies |
| `.env.example` | Placeholder configuration — copy it, never commit a real `.env` |

The two subprojects stay isolated: no traffic data enters a wildfire model and
no wildfire data enters a traffic model. Only navigation is shared.

---

## How to run the project

### Option A — VS Code (recommended here)

1. Open VS Code.
2. **File → Open Folder…** → select
   `C:\Users\DEll\OneDrive\Desktop\Climate_Smart_Cities`.
3. If VS Code asks, click **Yes, I trust the authors**.
4. Open `streamlit_app.py` so the launch configuration is active.
5. Press **F5**.
   - This runs the `Streamlit: Climate & Smart Cities` configuration from
     `.vscode/launch.json` in the **integrated terminal**.
   - It starts at **http://localhost:8503**.
6. Alternative: **Terminal → Run Task… → Run Climate & Smart Cities** (from
   `.vscode/tasks.json`). It uses the same port.

You will see a line like:

```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8503
```

Ctrl+C in the integrated terminal stops the app.

### Option B — PowerShell / terminal

```powershell
cd "C:\Users\DEll\OneDrive\Desktop\Climate_Smart_Cities"
python -m streamlit run streamlit_app.py --server.port 8501
```

Open **http://localhost:8501** in your browser. Use a different `--server.port`
if that one is busy. The app keeps running until you press **Ctrl+C**.

> **If your prompt starts with `(.venv)` and you get
> `No module named streamlit`:** that virtual environment is empty. Two fixes:
>
> 1. Install the dependencies into it once:
>    `python -m pip install -r requirements.txt`
> 2. Or select the interpreter that already has them: **Ctrl+Shift+P →
>    Python: Select Interpreter →
>    `C:\Users\DEll\AppData\Local\Programs\Python\Python312\python.exe`**.
>
> The local `.venv` in this folder has already been configured to see those
> system packages (`.venv\pyvenv.cfg` → `include-system-site-packages = true`),
> so the command above works as-is here.

### Option C — Run either project on its own

Both subprojects are still standalone copies:

```powershell
# Traffic only (15 pages)
cd "C:\Users\DEll\OneDrive\Desktop\Climate_Smart_Cities\traffic"
python -m streamlit run streamlit_app.py --server.port 8504

# Wildfire only (7 pages)
cd "C:\Users\DEll\OneDrive\Desktop\Climate_Smart_Cities\wildfire"
python -m streamlit run app.py --server.port 8505
```

---

## First-time setup on a new machine

The desktop copy already has the dependencies and a working local
`traffic/.env`. If you extracted the ZIP on another machine, do this once:

```powershell
cd "C:\Users\DEll\OneDrive\Desktop\Climate_Smart_Cities"

# 1. Install dependencies (Python 3.12 recommended)
python -m pip install -r requirements.txt

# 2. Create the local traffic configuration
copy .env.example traffic\.env
#    Open traffic\.env and set DB_PASSWORD to your local PostgreSQL password.

# 3. Initialize the traffic database (PostgreSQL must be running)
python -m database.init_db
```

The `database.init_db` command must be run **from the `traffic/` folder**:

```powershell
cd traffic
python -m database.init_db
python -m database.import_traffic_data --stride 6   # real METR-LA observations
python -m database.import_india_data                # real India daily rows
cd ..
```

The trained model checkpoints, scalers and processed arrays are bundled, so
**no retraining is required** to run the dashboards.

### PostgreSQL role (only if you do not have one)

Run once in `psql` as a superuser, then set the same password in `traffic/.env`:

```sql
CREATE ROLE urban_traffic_app LOGIN PASSWORD 'choose_a_local_password' CREATEDB;
```

Wildfire uses local SQLite at `wildfire/data/wildfire.db` by default and needs
no credentials.

---

## Navigation after launch

| Group | Pages | Start here |
|---|---|---|
| Main (default) | Project launcher | `00_Main_Home.py` |
| India (first preference) | 7 | India overview |
| Los Angeles traffic forecasting | 8 | LA speed forecast (+30 / +60) |
| Wildfire spread & risk mapping | 7 | Wildfire home |

On the main page, click **Urban Traffic Forecasting** or **Wildfire Risk
Mapping** (or any of the buttons inside the project panels) to go straight to
that project. Deep links such as `/india`, `/forecast` and `/wildfire_home`
also work.

---

## Verify the installation

```powershell
cd "C:\Users\DEll\OneDrive\Desktop\Climate_Smart_Cities\traffic"
python -m pytest tests -q        # expected: 97 passed

cd "..\wildfire"
python -m pytest -q              # expected: 20 passed
```

A page-by-page Streamlit `AppTest` smoke test of all 23 pages reports
**0 exceptions**.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `http://localhost:8501` refuses to connect | The app was stopped. Run Option A (F5) or Option B again. |
| Port already in use | Change `--server.port` to 8502, 8503, etc. (and the port in `.vscode/launch.json` / `tasks.json`). |
| `No module named streamlit` inside `(.venv)` | The venv is empty. Run `python -m pip install -r requirements.txt` in it, or select the global Python 3.12 interpreter in VS Code (see Option B note above). |
| Database pages show `password authentication failed for user "urban_traffic_app"` | The role password and `traffic/.env` are out of sync. As a PostgreSQL superuser run `ALTER ROLE urban_traffic_app WITH LOGIN PASSWORD 'your_new_password';`, put the same value in `traffic/.env`, then restart Streamlit. Also confirm PostgreSQL is running and `python -m database.init_db` was run from `traffic/`. |
| `InconsistentVersionWarning` for the wildfire model | The forest was pickled with scikit-learn 1.9.1; the shared runtime is 1.7.2. It loads and tests pass. Use the wildfire project's own `.venv` for an exact reproduction. |
| Console 404s for `_stcore/health` on deep links | Harmless Streamlit client-side routing messages; the page still renders. |

---

## Security

The real `.env` files containing local database passwords are **not** included
in any export. Only `.env.example` with placeholders is provided. Never share
or commit a real `.env`.

## Honest scope notes

- METR-LA delivers a genuine **+30/+60 minute** forecast. The India dataset is
  **daily-only**, so its model predicts the **next recorded day**, not a
  sub-hourly forecast. The India rows never enter the METR-LA LSTM or its
  metrics.
- The wildfire side does **not** implement a multimodal CNN + tabular fusion
  model or a validated physical spread model. Its real data (FPA FOD and FIRMS
  aggregates) has no satellite imagery, wind, vegetation-dryness or elevation
  columns and no confirmed no-fire labels. Those fields were not fabricated.
  The severity classifier is conditional on a reported incident, the spread
  ellipse is an explicitly labelled user-input geometric scenario, and the
  system is **not** an emergency warning system.

Full data provenance, measured metrics and limitations are documented in
`traffic/README.md` and `wildfire/README.md`.
