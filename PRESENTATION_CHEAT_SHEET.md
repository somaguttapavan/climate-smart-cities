# Climate & Smart Cities — Presentation Cheat Sheet

One line per section. Use this while presenting; the full walkthrough is in `README.md`.

---

## 1. Repository structure

| Section | One-line explanation |
|---|---|
| `streamlit_app.py` | Single router for all 23 pages; defines the sidebar and dispatches each page. |
| `00_Main_Home.py` | Default landing page; the launcher into both projects. |
| `traffic/` | Self-contained traffic system: 15 pages, data, models, PostgreSQL, tests. |
| `wildfire/` | Self-contained wildfire system: 7 pages, data, model, tests. |
| `requirements.txt` | One dependency file covering both projects. |
| `.vscode/` | F5 launch config (port 8503), task and interpreter settings. |
| `.env.example` | Safe credential template; real `.env` is excluded from exports. |
| `README.md` | Complete terminal/VS Code run setup and troubleshooting. |

Architecture rule: **shared navigation only; no data crosses between the two systems.**

---

## 2. Main landing page (`00_Main_Home.py`)

| Section | One-line explanation |
|---|---|
| Styling block | Neutral corporate CSS (teal accent, uppercase eyebrow, no emojis or count cards). |
| Header block | "Climate & Smart Cities → Project overview → Select a system to review its data, pages and trained models." |
| Projects quick links | Two stretch buttons: Urban Traffic Forecasting and Wildfire Risk Mapping. |
| Traffic panel | Data line + two trained-model bullets + four buttons (India overview, LA forecast, India/LA performance). |
| Wildfire panel | Data line + random-forest bullet + warning caption + two buttons (home, performance). |
| Model comparison expander | One table: LA LSTM, India MLP, wildfire RF — target, fit size and real test result. |
| Source artifacts expander | Lists the seven saved JSON/CSV artifacts every displayed number is read from. |

---

## 3. Traffic — India pages (7)

### 9 — India overview (`9_india_daily.py`)
| Section | One-line explanation |
|---|---|
| Daily-only warning | states one road-day row per day, no time-of-day, not part of the +30/+60 model. |
| Other-system link | points to the wildfire project. |
| Areas on the map | 8 Bangalore areas plotted from real OSM coordinates. |
| Average speed by area | measured directly from the verified CSV. |
| Highest-speed roads | top 15 roads/junctions by reported mean speed. |
| Source manifest + links | shows dataset provenance and links into the India pipeline. |

### 10 — India next-day forecast (`10_india_forecast.py`)
| Section | One-line explanation |
|---|---|
| Title + caption | "India next-day forecast (separate model)" — never a +30/+60 claim. |
| Forecast settings | choose area and run the saved MLP. |
| Forecast result | predicted mean speed for the next recorded day (2024-08-10). |
| One area in detail | real recent history plus prediction; caption gives target date and history length. |
| Save this forecast | writes only to the separate India prediction table. |

### 11 — India historical observations (`11_india_observations.py`)
| Section | One-line explanation |
|---|---|
| Observed daily traffic | 8,936 real CSV rows, 2022-01-01 → 2024-08-09, no interpolation. |
| Area-day aggregates | 6,051 area-day rows averaged over reporting roads. |
| Road / junction observations | top 15 roads by mean reported speed. |
| Stored in PostgreSQL | rows read back from `india_daily_observations`. |
| Closing caption | every value is unchanged from the verified CSV or its DB copy. |

### 12 — India congestion (`12_india_congestion.py`)
| Section | One-line explanation |
|---|---|
| Presentation bands | real 0–100 Congestion Level mapped to readable bands. |
| Distribution | histogram of real daily area-day congestion values. |
| Congestion by area | areas ranked by real mean Congestion Level. |
| Congestion over time | daily mean of reported values. |
| Highest-congestion roads | top 15 roads/junctions. |

### 13 — India model performance (`13_india_model_performance.py`)
| Section | One-line explanation |
|---|---|
| Model comparison | MLP vs historical mean, lag-1 and lag-7 on the same held-out set. |
| Training and validation | real per-epoch loss history. |
| Per-area test error | measured MAE per area for model and best baseline. |
| Held-out predictions | first 200 real test-set predictions. |

### 14 — India data quality (`14_india_data_quality.py`)
| Section | One-line explanation |
|---|---|
| Measured dataset facts | 8,936 rows, 16 columns, 952 days, 8 areas, 16 roads, SHA-256 hash. |
| Temporal limitation | lag-1 −0.0186, lag-7 0.0454, no time-of-day field. |
| Chronological model split | 5,939 train / 1,195 test, no shuffling. |
| Geographic coverage | real area coordinates and Kaggle provenance. |

### 15 — India database & system (`15_india_database.py`)
| Section | One-line explanation |
|---|---|
| Storage schema | two India tables with uniqueness rules; METR-LA tables untouched. |
| Import report | 8,936 CSV rows → 6,051 area-day rows. |
| Saved next-day forecasts | 8 prediction rows read back. |
| Recent real observations | latest rows from the India observation table. |

---

## 4. Traffic — Los Angeles pages (8)

### 1 — LA overview (`1_overview.py`)
| Section | One-line explanation |
|---|---|
| KPI row | sensors, timesteps and dataset window at a glance. |
| Charts + live-style map | overview of network state. |
| Model comparison | lower MAE is better; real held-out test set. |
| How the system works | data → LSTM → forecasts → congestion. |
| Dataset window | 2012-03-01 → 2012-06-27, 5-minute sampling. |

### 2 — LA network map (`2_network.py`)
| Section | One-line explanation |
|---|---|
| India areas first | real Bangalore areas shown before LA sensors. |
| Choose a moment | pick a timestamp snapshot. |
| Network summary | reference time and aggregate state. |
| Sensor network map | 207 real METR-LA sensor positions. |
| Congestion breakdown | configurable speed thresholds, not official labels. |

### 3 — LA observations (`3_observations.py`)
| Section | One-line explanation |
|---|---|
| Select a window | choose time range and sensor. |
| Sensor observed speed | real per-sensor speed series. |
| Network mean speed | mean and median across all 207 sensors. |
| Rows in PostgreSQL | 1,182,384 rows; null means real outage, never 0 mph. |

### 4 — LA speed forecast (`4_forecast.py`)
| Section | One-line explanation |
|---|---|
| Forecast settings | choose +30 or +60 minutes and run the trained checkpoint. |
| Forecast result | predicted speeds from the promoted checkpoint. |
| Predicted vs observed | comparison chart. |
| All sensor predictions | full 207-sensor output. |
| Inspect one sensor | drill into a single sensor forecast. |
| Persist this forecast | saves 207 predictions per horizon to `traffic_predictions`. |

### 5 — LA congestion (`5_congestion.py`)
| Section | One-line explanation |
|---|---|
| How categories are defined | speed thresholds. |
| Select a window | sampling step for the chart. |
| Congestion over time | counts out of 207 sensors. |
| Forecast congestion | congestion derived from predicted speeds. |

### 6 — LA model performance (`6_model_performance.py`)
| Section | One-line explanation |
|---|---|
| Headline test metrics | MAE / RMSE / R² at +30 and +60. |
| LSTM vs baselines | persistence and other baselines. |
| Training curves | real loss history. |
| Stored training runs | from PostgreSQL. |
| Detailed evaluation charts | saved artifacts. |

### 7 — LA data quality (`7_data_quality.py`)
| Section | One-line explanation |
|---|---|
| Dataset provenance | METR-LA source and download facts. |
| Chronological splits | contiguous, no shuffling. |
| Outage handling | imputation policy. |
| Normalization | scaling approach. |
| Sensor graph | adjacency used by the model. |
| Exploratory data analysis | generated charts. |

### 8 — LA database & system (`8_database.py`)
| Section | One-line explanation |
|---|---|
| Connection and model | credentials omitted from display. |
| Tables | observations, predictions, training runs. |
| Bulk import report | 1,182,384 rows imported. |
| Stored forecasts | prediction rows. |
| Stored training history | training run rows. |

---

## 5. Wildfire pages (7)

### 00 — Wildfire home (`00_Home.py`)
| Section | One-line explanation |
|---|---|
| Title + warning | "Historical incident analysis and clearly labeled experimental scenarios" — not an emergency forecast. |
| Final fire size by class | reported acres by USDA size class on log scale; zero-acre records omitted. |
| Real report counts | summary of 423,901 FPA FOD incidents. |

### 01 — Historical explorer (`01_Historical_Explorer.py`)
| Section | One-line explanation |
|---|---|
| FIRMS caution | detections are not perimeters, unique incidents or forecasts. |
| Source caption | NASA FIRMS-derived state/season counts; FRP as pixel sum. |
| FPA FOD map | reported event locations; dots are not perimeters or risk areas. |

### 02 — Severity explorer (`02_Severity_Explorer.py`)
| Section | One-line explanation |
|---|---|
| Reported incident severity scenario | saved random forest predicts final size class from user inputs. |

### 03 — Spread scenario (`03_Spread_Scenario.py`)
| Section | One-line explanation |
|---|---|
| Illustrative spread geometry | user-input ellipse over a real incident; explicitly not a physical forecast. |

### 04 — Model performance (`04_Model_Performance.py`)
| Section | One-line explanation |
|---|---|
| Headline metrics | accuracy 0.848, balanced accuracy 0.336, macro F1 0.346, ROC-AUC 0.761. |
| Class report | precision/recall/F1 per size class. |
| Confusion matrix | errors by class. |
| Imbalance note | low balanced accuracy reflects mostly-Low reports. |

### 05 — Data management (`05_Data_Management.py`)
| Section | One-line explanation |
|---|---|
| Read-only upload inspection | curated FPA FOD files are never modified. |
| Recent risk scenarios | saved scenario rows. |

### 06 — Analytics (`06_Analytics.py`)
| Section | One-line explanation |
|---|---|
| Final acres by class | box plots of reported acres per USDA class, log scale. |
| Analytics charts | further charts from the real incident data. |

---

## 6. Cross-cutting sections

| Section | One-line explanation |
|---|---|
| Traffic data | METR-LA 207 sensors / 34,272 timesteps / 6,832 test windows; India 8,936 daily rows. |
| Traffic models | LSTM 4,624 params (+30/+60); India MLP 817 params (next recorded day). |
| Wildfire data | FPA FOD 423,901 reports; FIRMS India 1,282 rows / 3,130,599 detections / 35 states. |
| Wildfire model | Random forest fit on 150,001 reports (2020–2023), tested on 87,708 (2024). |
| Database | `urban_traffic_db`: 1,182,384 LA rows, 6,051 India area-days, 8 India predictions. |
| Verification | 97 + 20 tests passed; 23-page smoke, 0 exceptions; export ZIP 261 entries, `testzip OK`. |
| Scope limitation | No imagery/wind/vegetation/elevation fields exist in the data, so the multimodal CNN was not fabricated. |

---

## 7. Run commands

```powershell
cd "C:\Users\DEll\OneDrive\Desktop\Climate_Smart_Cities"
python -m streamlit run streamlit_app.py --server.port 8501
```
VS Code: open the folder, press **F5** (port 8503). Full setup in `README.md`.
