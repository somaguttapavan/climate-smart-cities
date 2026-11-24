import streamlit as st
import pandas as pd
import plotly.express as px
import json
from src.data_access import read_clean_data
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
st.title('Historical fire explorer')
india_path=ROOT/'data/processed/india_fire_detections_clean.csv'
available=['United States (FPA FOD incidents)']
counts_path=ROOT/'data/processed/india_seasonal_detection_counts.csv'
if counts_path.exists(): available.append('India (seasonal state counts)')
if india_path.exists(): available.append('India (satellite detection points)')
region=st.radio('Dataset / region',available,horizontal=True)
if region.startswith('India (satellite'):
    df=pd.read_csv(india_path,parse_dates=['acq_date'])
    st.info('India records are satellite thermal-anomaly detections, not confirmed unique incidents. Repeated detections may refer to the same fire. The U.S.-trained incident-severity model is not applied to India.')
    if df.empty: st.warning('India data file is empty. Import an official FSI or NASA FIRMS CSV using the documented collector.'); st.stop()
    meta_path=ROOT/'data/raw/india_fire_detections.metadata.json'
    if meta_path.exists():
        meta=json.loads(meta_path.read_text(encoding='utf-8')); st.caption(f"Source: {meta.get('source_name','India fire detection export')} · {meta.get('record_count',len(df)):,} rows · {meta.get('coverage_start','')} to {meta.get('coverage_end','')}")
    years=sorted(df.acq_date.dt.year.dropna().unique().astype(int)); selected=st.multiselect('Years',years,default=years,key='india_years')
    states=sorted(df.get('state',pd.Series(dtype=str)).dropna().unique()); picked_states=st.multiselect('States',states,default=states,key='india_states') if states else []
    d=df[df.acq_date.dt.year.isin(selected)]
    if states: d=d[d.state.isin(picked_states)]
    a,b,c=st.columns(3); a.metric('Satellite detections',f'{len(d):,}'); b.metric('Years',len(selected)); c.metric('Sensors',d.sensor.nunique() if 'sensor' in d else '—')
    plot=d.sample(min(len(d),50000),random_state=42) if len(d) else d
    fig=px.scatter_map(plot,lat='latitude',lon='longitude',color='sensor' if 'sensor' in plot else None,hover_data=[x for x in ['acq_date','state','confidence','frp'] if x in plot],zoom=3,center={'lat':22.5,'lon':79},height=600,map_style='carto-positron',title='India satellite fire detections (point observations)')
    st.plotly_chart(fig,width='stretch',alt='India satellite fire detection point observations')
    st.caption('FIRMS/FSI satellite detections do not represent fire perimeters, unique incidents, or forecasts. Sensor resolution and revisit intervals affect detection.')
    st.dataframe(d.head(100),width='stretch'); st.stop()
if region.startswith('India (seasonal'):
    df=pd.read_csv(counts_path)
    meta_path=ROOT/'data/raw/india_seasonal_detection_counts.metadata.json'
    st.info('India detections are summarized by state, season, year, and satellite sensor. Counts are repeatable thermal-anomaly observations, not confirmed unique wildfire incidents or perimeters. The U.S. severity model is not applied.')
    if meta_path.exists():
        meta=json.loads(meta_path.read_text(encoding='utf-8')); st.caption(f"Source: {meta.get('source', meta.get('dataset', 'India seasonal detection counts'))} · {meta.get('year_min', '')}–{meta.get('year_max', '')} · {meta.get('source_url', '')}")
    years=sorted(df.year.unique().astype(int)); selected=st.multiselect('Years',years,default=years,key='india_count_years')
    seasons=sorted(df.season.unique()); picked_seasons=st.multiselect('Fire seasons',seasons,default=seasons,key='india_count_seasons')
    states=sorted(df.state.unique()); picked_states=st.multiselect('States',states,default=states,key='india_count_states')
    d=df[df.year.isin(selected)&df.season.isin(picked_seasons)&df.state.isin(picked_states)]
    a,b,c=st.columns(3); a.metric('Satellite detections',f"{int(d.detections.sum()):,}"); b.metric('States represented',d.state.nunique()); c.metric('Season / sensor groups',f'{len(d):,}')
    yearly=d.groupby(['year','season'],as_index=False).detections.sum()
    fig=px.bar(yearly,x='year',y='detections',color='season',barmode='group',title='India satellite detections by fire season and year')
    st.plotly_chart(fig,width='stretch',alt='India satellite fire detection counts grouped by year and season')
    state_totals=d.groupby('state',as_index=False).detections.sum().sort_values('detections',ascending=False)
    st.plotly_chart(px.bar(state_totals.head(20),x='detections',y='state',orientation='h',title='States with the most detections in selected period'),width='stretch',alt='India states ranked by satellite fire detections')
    st.dataframe(d.sort_values(['year','season','state','sensor']),width='stretch')
    st.caption('Source: NASA FIRMS-derived, state- and season-aggregated counts published by Reclaim Chennai. FRP is the sum of pixel fire radiative power (MW) where available; it is not burned area.')
    st.stop()
path=ROOT/'data/processed/fpa_fod_2020_2024_clean.csv'
if not path.exists(): st.warning('Run preprocessing first.'); st.stop()
df=read_clean_data(path); years=sorted(df.fire_year.dropna().astype(int).unique())
selected=st.multiselect('Years',years,default=years)
states=sorted(df.state.dropna().unique()); picked_states=st.multiselect('States / territories',states,default=states)
classes=sorted(df.fire_size_class.dropna().unique()); picked_classes=st.multiselect('Reported size class',classes,default=classes)
d=df[df.fire_year.isin(selected)&df.state.isin(picked_states)&df.fire_size_class.isin(picked_classes)]
a,b,c=st.columns(3); a.metric('Reported incidents',f'{len(d):,}'); b.metric('Years',len(selected)); c.metric('Median final size (ac)',f'{d.fire_size.median():,.1f}')
plot=d.sample(min(len(d),50000),random_state=42) if len(d) else d
fig=px.scatter_map(plot,lat='latitude',lon='longitude',color='fire_size_class',hover_name='state',hover_data=['fire_year','fire_size','month'],zoom=2,height=600,map_style='carto-positron',title='Reported fire origins (not fire perimeters or risk forecast)')
st.plotly_chart(fig,width='stretch',alt='Filtered historical fire origin locations')
st.caption('FPA FOD reported event locations only. Dots do not represent fire perimeters or areas of risk.')
