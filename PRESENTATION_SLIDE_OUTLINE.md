# Climate & Smart Cities — Slide Outline

Suggested 15-slide talk for a team lead. Each slide has the on-screen content and short speaker notes.

---

## Slide 1 — Title
**Climate & Smart Cities: Real-Data Traffic and Wildfire Forecasting**

- One Streamlit app, two isolated systems
- 23 pages, 3 trained models, real datasets only

*Notes: "This is the combined deliverable. I'll walk through the structure, each section, the models, and how to run it."*

---

## Slide 2 — The brief and what was delivered

- Traffic brief: predict bottlenecks 30–60 minutes ahead from road-sensor data (METR-LA/PeMS), GNN or LSTM
- Wildfire brief: satellite imagery + wind + vegetation + elevation, multimodal CNN fusion, NASA FIRMS
- Delivered: LSTM short-horizon traffic model, separate India next-day model, random-forest wildfire severity classifier, labelled spread scenario
- Every displayed figure comes from a saved evaluation artifact — nothing invented

*Notes: "Where the brief asked for inputs we didn't have, we documented the gap rather than fabricating data."*

---

## Slide 3 — Architecture: one app, two isolated systems

```
streamlit_app.py  (23-page router)
├── 00_Main_Home.py        landing page
├── traffic/   15 pages   data + models + PostgreSQL
└── wildfire/  7 pages    data + model + scenarios
```

- Shared navigation only
- No traffic value enters a wildfire model; no wildfire value enters a traffic model

*Notes: "The only thing the two projects share is the sidebar and launcher. Their data pipelines and databases are separate."*

---

## Slide 4 — Main landing page sections

- Neutral corporate header: "Project overview"
- Quick project links (traffic, wildfire)
- Traffic panel: data, two trained-model bullets, four buttons
- Wildfire panel: data, one model bullet, warning, two buttons
- Expanders: Model comparison, Source artifacts

*Notes: "It's a control panel. All numbers are read at runtime from seven saved JSON/CSV artifacts."*

---

## Slide 5 — Traffic data and models

| Model | Data | Task | Real result |
|---|---|---|---|
| LSTM (4,624 params) | METR-LA, 207 sensors, 6,832 test windows | +30/+60 min speed | MAE 3.93/4.86, R² 0.717/0.580 |
| India MLP (817 params) | Bangalore CSV, 8,936 rows, 1,195 test | next recorded day | MAE 7.30 vs 7.39 baseline, R² 0.031 |

- Honest notes: +30 MAE slightly worse than persistence; India is daily-only with near-zero lag-1 autocorrelation

*Notes: "We report the baseline comparisons openly. The India CSV has no time-of-day field, so a genuine 30-minute forecast is impossible from it."*

---

## Slide 6 — Traffic: India pages (1 of 2)

- **9 India overview** — daily-only warning, 8-area map, average speed, top roads, source manifest
- **10 India forecast** — next-day forecast settings, result, one-area detail, save to separate table
- **11 India observations** — 8,936 real rows, 6,051 area-day aggregates, top roads, DB read-back

*Notes: "India is the first project group in the sidebar, as requested. These three pages cover exploration, forecasting and stored observations."*

---

## Slide 7 — Traffic: India pages (2 of 2)

- **12 India congestion** — real 0–100 congestion bands, distribution, by area, over time, top roads
- **13 India performance** — model comparison, training curves, per-area MAE, held-out predictions
- **14 India data quality** — measured facts, temporal limitation, chronological split, source
- **15 India database** — schema, import report, saved forecasts, recent observations

*Notes: "The remaining four pages cover analysis, evaluation, data honesty and persistence. India tables are separate from METR-LA tables."*

---

## Slide 8 — Traffic: Los Angeles pages (1 of 2)

- **1 Overview** — KPI row, charts, live-style map, model comparison, dataset window
- **2 Network map** — India areas first, then 207 LA sensors; choose a moment, network summary, congestion breakdown
- **3 Observations** — per-sensor and network series, 1,182,384 PostgreSQL rows, outage handling
- **4 Forecast** — settings, +30/+60 result, predicted vs observed, all sensors, one sensor, persist

*Notes: "The forecast page runs the promoted production checkpoint and can save 207 predictions per horizon."*

---

## Slide 9 — Traffic: Los Angeles pages (2 of 2)

- **5 Congestion** — speed-derived categories, congestion over time, forecast congestion
- **6 Model performance** — headline metrics, baselines, training curves, stored runs, charts
- **7 Data quality** — provenance, chronological splits, outages, normalization, sensor graph, EDA
- **8 Database** — connection, tables, import report, stored forecasts and training history

*Notes: "These four pages close the loop from raw data to evaluation and persistence."*

---

## Slide 10 — Wildfire data and model

- 423,901 real FPA FOD incidents (2020–2024); 1,282 FIRMS India state/season rows, 3,130,599 detections, 35 states
- Random forest: fit 150,001 reports (2020–2023), test 87,708 (2024)
- Test: accuracy 0.848, balanced accuracy 0.336, macro F1 0.346, ROC-AUC 0.761
- Leakage fields excluded; low balanced accuracy reflects class imbalance

*Notes: "The classifier predicts final reported fire-size class conditional on a reported incident — not ignition probability."*

---

## Slide 11 — Wildfire pages (1 of 2)

- **00 Home** — title, warning, final fire size by class, real report counts
- **01 Historical explorer** — FPA FOD event locations and FIRMS detections with explicit cautions
- **02 Severity explorer** — saved classifier applied to user-input reported incident

*Notes: "The cautions are deliberate: satellite detections are not perimeters and the dots are not risk areas."*

---

## Slide 12 — Wildfire pages (2 of 2)

- **03 Spread scenario** — user-input ellipse; illustrative geometry, not a physical forecast
- **04 Model performance** — metrics, class report, confusion matrix, imbalance note
- **05 Data management** — read-only uploaded-file inspection, recent scenarios
- **06 Analytics** — reported acres by official USDA class, analytics charts

*Notes: "The spread page is the only scenario-style output and is labelled as such everywhere."*

---

## Slide 13 — Database and verification

- `urban_traffic_db`: 1,182,384 LA observations, 6,051 India area-day rows, 8 India predictions
- 97 traffic tests + 20 wildfire tests passed
- 23-page AppTest smoke: 0 exceptions
- Export ZIP: 261 entries, `testzip OK`, `.env` excluded, `.env.example` included

*Notes: "These are the numbers I can quote as evidence that the build is complete and clean."*

---

## Slide 14 — Limitations and next steps

- Multimodal CNN not built: bundled real data has no imagery, wind, vegetation dryness, elevation or confirmed no-fire labels
- India is next-day only because the CSV is daily-only
- +30-minute LSTM MAE slightly trails persistence; reported honestly
- Next step: obtain FIRMS imagery plus wind/vegetation/elevation rasters and no-fire samples, then train the fusion model

*Notes: "I want to be explicit about this so nobody assumes the CNN exists. The data wasn't available, and we didn't invent it."*

---

## Slide 15 — How to run / Q&A

```powershell
cd "C:\Users\DEll\OneDrive\Desktop\Climate_Smart_Cities"
python -m streamlit run streamlit_app.py --server.port 8501
```

- Open `http://localhost:8501`
- VS Code: open folder, press **F5** → port 8503
- Full setup, PostgreSQL role fix and troubleshooting in `README.md`
- Companion one-line reference: `PRESENTATION_CHEAT_SHEET.md`

*Notes: "Happy to walk through any page live or hand over the cheat sheet."*
