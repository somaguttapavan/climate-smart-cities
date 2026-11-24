"""Climate & Smart Cities — one Streamlit app for two real data systems.

The default page is ``00_Main_Home.py``, a launcher showing both projects and
their three trained models with clickable links into each project.

Combines:
  * Urban Traffic Flow & Congestion Forecasting (India next-day + METR-LA +30/+60)
  * Wildfire Spread & Risk Mapping (FPA FOD + NASA FIRMS India detections)

Both subprojects remain separate codebases under ``traffic/`` and ``wildfire/``.
Nothing is merged at the data/model level: no traffic value feeds the wildfire
model and no wildfire value feeds the traffic models. Only the navigation and
the launch experience are shared.

Run with:
    python -m streamlit run streamlit_app.py --server.port 8501
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent

# Both subprojects import their own top-level packages (frontend/backend and
# src/config). Make both roots importable before any page is executed.
for subproject in ("traffic", "wildfire"):
    candidate = str(ROOT / subproject)
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

st.set_page_config(
    page_title="Climate & Smart Cities",
    page_icon=":material/public:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.caption("**Climate & Smart Cities** · two real, isolated data systems")

traffic_pages = ROOT / "traffic" / "app_pages"
wildfire_pages = ROOT / "wildfire" / "app_pages"

page = st.navigation(
    {
        "Main": [
            st.Page(
                "00_Main_Home.py",
                title="Main home — choose a project",
                url_path="main",
                icon=":material/home:",
                default=True,
            ),
        ],
        "India (first preference)": [
            st.Page(
                "traffic/app_pages/9_india_daily.py",
                title="India overview",
                url_path="india",
                icon=":material/public:",
            ),
            st.Page(
                "traffic/app_pages/10_india_forecast.py",
                title="India next-day forecast",
                url_path="india_forecast",
                icon=":material/query_stats:",
            ),
            st.Page(
                "traffic/app_pages/11_india_observations.py",
                title="India observations",
                url_path="india_observations",
                icon=":material/history:",
            ),
            st.Page(
                "traffic/app_pages/12_india_congestion.py",
                title="India congestion analysis",
                url_path="india_congestion",
                icon=":material/analytics:",
            ),
            st.Page(
                "traffic/app_pages/13_india_model_performance.py",
                title="India model performance",
                url_path="india_model_performance",
                icon=":material/bar_chart:",
            ),
            st.Page(
                "traffic/app_pages/14_india_data_quality.py",
                title="India data quality",
                url_path="india_data_quality",
                icon=":material/verified:",
            ),
            st.Page(
                "traffic/app_pages/15_india_database.py",
                title="India database & system",
                url_path="india_database",
                icon=":material/storage:",
            ),
        ],
        "Los Angeles traffic forecasting": [
            st.Page(
                "traffic/app_pages/1_overview.py",
                title="LA overview",
                url_path="la_overview",
                icon=":material/home:",
            ),
            st.Page(
                "traffic/app_pages/4_forecast.py",
                title="LA speed forecast (+30 / +60)",
                url_path="forecast",
                icon=":material/query_stats:",
            ),
            st.Page(
                "traffic/app_pages/2_network.py",
                title="LA sensor network map",
                url_path="la_network",
                icon=":material/traffic:",
            ),
            st.Page(
                "traffic/app_pages/3_observations.py",
                title="LA historical observations",
                url_path="la_observations",
                icon=":material/history:",
            ),
            st.Page(
                "traffic/app_pages/5_congestion.py",
                title="LA congestion analysis",
                url_path="la_congestion",
                icon=":material/analytics:",
            ),
            st.Page(
                "traffic/app_pages/6_model_performance.py",
                title="LA model performance",
                url_path="la_model_performance",
                icon=":material/bar_chart:",
            ),
            st.Page(
                "traffic/app_pages/7_data_quality.py",
                title="LA data quality",
                url_path="la_data_quality",
                icon=":material/verified:",
            ),
            st.Page(
                "traffic/app_pages/8_database.py",
                title="LA database & system",
                url_path="la_database",
                icon=":material/storage:",
            ),
        ],
        "Wildfire spread & risk mapping": [
            st.Page(
                "wildfire/app_pages/00_Home.py",
                title="Wildfire home",
                url_path="wildfire_home",
                icon=":material/local_fire_department:",
            ),
            st.Page(
                "wildfire/app_pages/01_Historical_Explorer.py",
                title="Wildfire historical explorer",
                url_path="wildfire_historical",
                icon=":material/map:",
            ),
            st.Page(
                "wildfire/app_pages/02_Severity_Explorer.py",
                title="Wildfire severity scenario",
                url_path="wildfire_severity",
                icon=":material/analytics:",
            ),
            st.Page(
                "wildfire/app_pages/03_Spread_Scenario.py",
                title="Wildfire spread scenario",
                url_path="wildfire_spread",
                icon=":material/local_fire_department:",
            ),
            st.Page(
                "wildfire/app_pages/04_Model_Performance.py",
                title="Wildfire model performance",
                url_path="wildfire_model",
                icon=":material/query_stats:",
            ),
            st.Page(
                "wildfire/app_pages/05_Data_Management.py",
                title="Wildfire data management",
                url_path="wildfire_data",
                icon=":material/database:",
            ),
            st.Page(
                "wildfire/app_pages/06_Analytics.py",
                title="Wildfire analytics",
                url_path="wildfire_analytics",
                icon=":material/monitoring:",
            ),
        ],
    },
    position="sidebar",
    expanded=True,
)
page.run()
