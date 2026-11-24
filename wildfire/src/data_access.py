"""Cached access to the bundled historical dataset for Streamlit pages."""
from pathlib import Path
import pandas as pd
import streamlit as st

@st.cache_data(max_entries=1,show_spinner='Loading historical fire records...')
def load_clean_data(path:str,modified_ns:int)->pd.DataFrame:
    """Load once per dataset version; file mtime invalidates the cached value."""
    del modified_ns
    return pd.read_csv(Path(path))

def read_clean_data(path:Path)->pd.DataFrame:
    return load_clean_data(str(path.resolve()),path.stat().st_mtime_ns)
