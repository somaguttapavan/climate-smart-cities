"""Main landing page for Climate & Smart Cities.

A clean launcher for the two completed projects and the models trained in
them. Every number shown is read from the saved evaluation artifacts.
Clicking a project opens that project.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
TRAFFIC = ROOT / "traffic"
WILDFIRE = ROOT / "wildfire"


def _read_json(path: Path) -> dict:
    """Read a saved artifact verbatim; fail loudly rather than invent values."""
    return json.loads(path.read_text(encoding="utf-8"))


# --- Real artifacts -------------------------------------------------------
la = _read_json(TRAFFIC / "results" / "evaluation" / "metrics.json")
india = _read_json(TRAFFIC / "results" / "india_evaluation" / "metrics.json")
india_manifest = _read_json(
    TRAFFIC / "data" / "raw" / "india" / "india_dataset_manifest.json"
)
wildfire = _read_json(
    WILDFIRE / "data" / "reports" / "phase_5_model_evaluation.json"
)
wildfire_quality = _read_json(
    WILDFIRE / "data" / "reports" / "phase_3_preprocessing_quality.json"
)
wildfire_config = _read_json(
    WILDFIRE / "data" / "reports" / "phase_5_training_configuration.json"
)
firms = pd.read_csv(
    WILDFIRE / "data" / "processed" / "india_seasonal_detection_counts.csv"
)

la30 = la["comparison"]["summary"]["lstm"]["30_min"]
la60 = la["comparison"]["summary"]["lstm"]["60_min"]
p30 = la["comparison"]["summary"]["persistence"]["30_min"]
p60 = la["comparison"]["summary"]["persistence"]["60_min"]
india_model = india["comparison"]["summary"]["IndiaNextDayMLP"]
india_baseline_name = india["comparison"]["best_baseline_by_mae"]
india_baseline = india["comparison"]["summary"][india_baseline_name]
wf_test = wildfire["test_metrics"]
india_file = india_manifest["files"][0]

st.markdown(
    """
<style>
.ccs-head {
    border-left: 4px solid #1f6f8b;
    padding: .1rem 0 .1rem 1rem;
    margin: 0 0 .6rem 0;
}
.ccs-head .eyebrow {
    font-size: .72rem;
    letter-spacing: .14em;
    text-transform: uppercase;
    color: #5f7889;
    font-weight: 700;
}
.ccs-head h1 { font-size: 1.9rem; margin: .25rem 0; font-weight: 700; }
.ccs-head p { margin: 0; color: #44586a; }
.ccs-rule {
    height: 1px;
    background: linear-gradient(90deg, #1f6f8b 0%, #d6e2e8 35%, transparent 100%);
    margin: .9rem 0 1.2rem;
}
.ccs-tag {
    display: inline-block;
    border: 1px solid #d6e2e8;
    border-radius: 4px;
    padding: .15rem .55rem;
    font-size: .7rem;
    letter-spacing: .1em;
    text-transform: uppercase;
    font-weight: 700;
    color: #1f6f8b;
    background: #f4f8fa;
}
.ccs-tag.fire {
    color: #a04a1e;
    border-color: #ecd8c9;
    background: #fdf6f1;
}
[data-testid="stPageLink-NavLink"] {
    border-radius: 6px !important;
    font-weight: 600 !important;
    font-size: .9rem !important;
}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<div class="ccs-head">
  <div class="eyebrow">Climate &amp; Smart Cities</div>
  <h1>Project overview</h1>
  <p>Select a system to review its data, pages and trained models.</p>
</div>
<div class="ccs-rule"></div>
""",
    unsafe_allow_html=True,
)

st.markdown("**Projects**")
quick_traffic, quick_wildfire = st.columns(2)
with quick_traffic:
    st.page_link(
        "traffic/app_pages/9_india_daily.py",
        label="Urban Traffic Forecasting",
        icon=":material/arrow_forward:",
        width="stretch",
    )
with quick_wildfire:
    st.page_link(
        "wildfire/app_pages/00_Home.py",
        label="Wildfire Risk Mapping",
        icon=":material/arrow_forward:",
        width="stretch",
    )

st.divider()

# --- Project 1: Urban traffic --------------------------------------------
with st.container(border=True):
    st.markdown(
        '<span class="ccs-tag">Traffic forecasting</span>',
        unsafe_allow_html=True,
    )
    st.subheader("Urban Traffic Flow & Congestion Forecasting")
    st.caption("India first preference · METR-LA short horizon")

    st.markdown(
        f"**Data** — METR-LA ({la['sensors']} sensors, "
        f"{la['test_windows']:,} test windows) and the supplementary India CSV "
        f"({india_file['rows']:,} daily rows, "
        f"{india_file['locations']['areas']} Bangalore areas, "
        f"{india_file['date_range']}). The India rows never enter the METR-LA "
        "model or its metrics."
    )
    st.markdown("**Trained models**")
    st.markdown(
        f"- **{la['model']}** — METR-LA **+30 / +60 minute** speed forecast, "
        f"{la['parameter_count']:,} parameters. Test MAE "
        f"**{la30['mae']:.2f} / {la60['mae']:.2f} mph**, R² "
        f"**{la30['r2']:.3f} / {la60['r2']:.3f}**. At +60 min it beats "
        f"persistence (MAE {p60['mae']:.2f}); at +30 min its MAE "
        f"({la30['mae']:.2f}) is slightly above persistence "
        f"({p30['mae']:.2f}) — reported honestly."
    )
    st.markdown(
        f"- **{india['model']}** — India **next recorded day** mean-speed "
        f"model, {india['parameter_count']:,} parameters, "
        f"{india['n_test']:,} test samples. Test MAE "
        f"**{india_model['mae']:.2f}** against the best baseline "
        f"({india_baseline_name.replace('_', ' ')}) "
        f"**{india_baseline['mae']:.2f}**; R² **{india_model['r2']:.3f}**. "
        "The CSV is daily-only, so this is **not** a +30/+60-minute forecast."
    )

    t_col1, t_col2 = st.columns(2)
    with t_col1:
        st.page_link(
            "traffic/app_pages/9_india_daily.py",
            label="India overview",
            icon=":material/public:",
            width="stretch",
        )
    with t_col2:
        st.page_link(
            "traffic/app_pages/4_forecast.py",
            label="LA speed forecast",
            icon=":material/query_stats:",
            width="stretch",
        )
    t_col3, t_col4 = st.columns(2)
    with t_col3:
        st.page_link(
            "traffic/app_pages/13_india_model_performance.py",
            label="India performance",
            icon=":material/bar_chart:",
            width="stretch",
        )
    with t_col4:
        st.page_link(
            "traffic/app_pages/6_model_performance.py",
            label="LA performance",
            icon=":material/bar_chart:",
            width="stretch",
        )

# --- Project 2: Wildfire --------------------------------------------------
with st.container(border=True):
    st.markdown(
        '<span class="ccs-tag fire">Wildfire risk</span>',
        unsafe_allow_html=True,
    )
    st.subheader("Wildfire Spread & Risk Mapping")
    st.caption("FPA FOD incidents · NASA FIRMS India detections")

    st.markdown(
        f"**Data** — {wildfire_quality['output_rows']:,} FPA FOD reported "
        "incidents (2020–2024) and "
        f"{len(firms):,} NASA FIRMS-derived India state/season rows covering "
        f"{int(firms['detections'].sum()):,} satellite detections across "
        f"{firms['state'].nunique()} states."
    )
    st.markdown("**Trained model**")
    st.markdown(
        f"- **{wildfire_config['selected']}** severity classifier — final "
        "reported fire-size class conditional on a reported incident, fit on "
        f"{wildfire['split']['counts']['final_fit_sampled_2020_2023']:,} real "
        f"reports from {wildfire['split']['train']} and tested on "
        f"{wildfire['split']['counts']['test']:,} reports from "
        f"{wildfire['split']['test']}. Test accuracy "
        f"**{wf_test['accuracy']:.3f}**, balanced accuracy "
        f"**{wf_test['balanced_accuracy']:.3f}**, macro F1 "
        f"**{wf_test['macro_f1']:.3f}**, ROC-AUC "
        f"**{wf_test['roc_auc_ovr_macro']:.3f}**."
    )
    st.caption(wildfire["warning"])

    w_col1, w_col2 = st.columns(2)
    with w_col1:
        st.page_link(
            "wildfire/app_pages/00_Home.py",
            label="Wildfire home",
            icon=":material/local_fire_department:",
            width="stretch",
        )
    with w_col2:
        st.page_link(
            "wildfire/app_pages/04_Model_Performance.py",
            label="Wildfire performance",
            icon=":material/query_stats:",
            width="stretch",
        )

st.divider()

with st.expander("Model comparison"):
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Project": "Urban traffic",
                    "Model": la["model"],
                    "Trained on": f"METR-LA ({la['sensors']} sensors)",
                    "Target / horizon": "Speed at +30 / +60 minutes",
                    "Size / fit": f"{la['parameter_count']:,} parameters",
                    "Real test result": (
                        f"+30 MAE {la30['mae']:.2f}, R² {la30['r2']:.3f} · "
                        f"+60 MAE {la60['mae']:.2f}, R² {la60['r2']:.3f}"
                    ),
                },
                {
                    "Project": "Urban traffic",
                    "Model": india["model"],
                    "Trained on": f"India CSV ({india['n_samples']:,} samples)",
                    "Target / horizon": india["horizon"],
                    "Size / fit": f"{india['parameter_count']:,} parameters",
                    "Real test result": (
                        f"MAE {india_model['mae']:.2f} (best baseline "
                        f"{india_baseline['mae']:.2f}), R² {india_model['r2']:.3f}"
                    ),
                },
                {
                    "Project": "Wildfire",
                    "Model": wildfire_config["selected"],
                    "Trained on": (
                        f"FPA FOD {wildfire['split']['train']}–"
                        f"{wildfire['split']['validation']}"
                    ),
                    "Target / horizon": wildfire["target"],
                    "Size / fit": (
                        f"{wildfire['split']['counts']['final_fit_sampled_2020_2023']:,} "
                        "fit samples"
                    ),
                    "Real test result": (
                        f"accuracy {wf_test['accuracy']:.3f}, balanced accuracy "
                        f"{wf_test['balanced_accuracy']:.3f}, macro F1 "
                        f"{wf_test['macro_f1']:.3f}, ROC-AUC "
                        f"{wf_test['roc_auc_ovr_macro']:.3f}"
                    ),
                },
            ]
        ),
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "Figures come from the projects' saved evaluation artifacts. The two "
        "systems stay isolated: no traffic value enters a wildfire model and "
        "no wildfire value enters a traffic model."
    )

with st.expander("Source artifacts"):
    st.code(
        "\n".join(
            [
                "traffic/results/evaluation/metrics.json",
                "traffic/results/india_evaluation/metrics.json",
                "traffic/data/raw/india/india_dataset_manifest.json",
                "wildfire/data/reports/phase_3_preprocessing_quality.json",
                "wildfire/data/reports/phase_5_model_evaluation.json",
                "wildfire/data/reports/phase_5_training_configuration.json",
                "wildfire/data/processed/india_seasonal_detection_counts.csv",
            ]
        ),
        language="text",
    )
