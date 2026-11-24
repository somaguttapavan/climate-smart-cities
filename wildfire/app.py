"""Streamlit multipage router."""
import streamlit as st

st.set_page_config(page_title='Wildfire spread & risk mapping',page_icon='🌲',layout='wide')
pages=[
    st.Page('app_pages/00_Home.py',title='Home dashboard',icon=':material/home:',default=True),
    st.Page('app_pages/01_Historical_Explorer.py',title='Historical explorer',icon=':material/map:'),
    st.Page('app_pages/02_Severity_Explorer.py',title='Severity scenario',icon=':material/analytics:'),
    st.Page('app_pages/03_Spread_Scenario.py',title='Spread scenario',icon=':material/local_fire_department:'),
    st.Page('app_pages/04_Model_Performance.py',title='Model performance',icon=':material/query_stats:'),
    st.Page('app_pages/05_Data_Management.py',title='Data management',icon=':material/database:'),
    st.Page('app_pages/06_Analytics.py',title='Analytics',icon=':material/monitoring:'),
]
st.navigation(pages).run()
