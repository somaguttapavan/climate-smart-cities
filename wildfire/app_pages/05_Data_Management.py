from pathlib import Path
import streamlit as st
import pandas as pd
from src.database.repository import initialize,recent_predictions
from src.preprocessing.validation import validate_upload
ROOT=Path(__file__).resolve().parents[1]; st.title('Data management')
uploaded=st.file_uploader('Inspect a CSV (inspection only; does not merge data into production)',type=['csv'])
if uploaded:
    df=pd.read_csv(uploaded,nrows=10000); report=validate_upload(df); st.json(report); a,b=st.columns(2); a.metric('Rows inspected (max 10,000)',len(df)); b.metric('Columns',len(df.columns)); st.dataframe(df.head(100)); st.dataframe(df.isna().sum().rename('missing').to_frame())
if st.button('Initialize local database tables'):
    try: initialize(); st.success('Database tables initialized.')
    except Exception as e: st.error(str(e))
st.subheader('Recent risk scenarios')
try:
    rows=recent_predictions(); st.dataframe(pd.DataFrame([dict(x) for x in rows]))
except Exception as e: st.info(f'Database is unavailable: {e}')
st.caption('Data upload is read-only inspection; curated FPA FOD files remain unmodified.')
if st.button('Retrain severity model from the bundled cleaned dataset'):
    try:
        from src.training.train_severity import train
        with st.spinner('Training and evaluating candidate models...'):
            result=train()
        from src.prediction.service import load_model
        load_model.cache_clear()
        st.success(f"Saved model: {result['selected_model']}; held-out macro F1 {result['test_metrics']['macro_f1']:.3f}")
    except Exception as e: st.error(f'Retraining failed: {e}')
