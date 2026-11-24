from pathlib import Path
import json
import streamlit as st
import pandas as pd
import plotly.express as px
from src.data_access import read_clean_data
ROOT=Path(__file__).resolve().parents[1]
st.title('Wildfire Spread & Risk Mapping System')
st.caption('Historical incident analysis and clearly labeled experimental scenarios')
st.warning('This application is not an official warning system. Incident severity is conditional on a reported fire; the spread page is illustrative geometry, not a physical forecast.')
data=ROOT/'data/processed/fpa_fod_2020_2024_clean.csv'
if not data.exists(): st.info('Prepare data and model using the commands in README.md.'); st.stop()
df=read_clean_data(data); df['fire_year']=pd.to_numeric(df.fire_year,errors='coerce')
a,b,c,d=st.columns(4); a.metric('Historical reports',f'{len(df):,}'); b.metric('Year range',f"{int(df.fire_year.min())}–{int(df.fire_year.max())}"); c.metric('States / territories',df.state.nunique()); d.metric('Latest discovery date',str(df.discovery_date.max()))
size_data=df.loc[df.fire_size.gt(0)&df.fire_size_class.notna(),['fire_size','fire_size_class']].copy(); size_data['fire_size_class']=size_data.fire_size_class.astype(str)
size_classes=[c for c in list('ABCDEFG') if c in set(size_data.fire_size_class)]
size_plot=pd.concat([g.sample(n=min(3000,len(g)),random_state=42) for _,g in size_data.groupby('fire_size_class')]) if len(size_data) else size_data
st.subheader('Final reported fire size by class')
st.caption('Reported acres grouped by official size class; logarithmic scale. Zero-acre records are omitted.')
size_fig=px.box(size_plot,x='fire_size_class',y='fire_size',category_orders={'fire_size_class':size_classes},log_y=True,points=False,labels={'fire_size_class':'Official size class','fire_size':'Final reported size (acres)'},title='Final reported size distribution · logarithmic acres')
st.plotly_chart(size_fig,width='stretch',alt='Box plot of final reported fire size in acres for each official class, logarithmic scale')
left,right=st.columns(2)
yearly=df.groupby('fire_year').size().rename('Reported incidents').reset_index(); left.plotly_chart(px.bar(yearly,x='fire_year',y='Reported incidents',title='Reports by year'),width='stretch',alt='Historical incident counts by year')
monthly=df.groupby('month').size().rename('Reported incidents').reset_index(); right.plotly_chart(px.bar(monthly,x='month',y='Reported incidents',title='Reports by discovery month'),width='stretch',alt='Historical incident counts by discovery month')
fig=px.scatter_map(df.sample(min(len(df),15000),random_state=42),lat='latitude',lon='longitude',color='fire_size_class',hover_name='state',hover_data=['fire_year','fire_size'],zoom=2,height=500,map_style='carto-positron',title='Historical fire-origin reports')
st.plotly_chart(fig,width='stretch',alt='Historical reported fire origin coordinates across the United States'); st.caption('Map markers show reported ignition/origin coordinates and are not perimeters, risk surfaces, or live detections.')
report=ROOT/'data/reports/phase_5_model_evaluation.json'
if report.exists():
    res=json.loads(report.read_text(encoding='utf-8')); st.subheader('Model status'); st.write(f"Selected: **{res['selected_model']}** | 2024 macro F1: **{res['test_metrics']['macro_f1']:.3f}** | target: severity conditional on an incident")
    cfg=ROOT/'data/reports/phase_5_training_configuration.json'
    if cfg.exists(): st.caption('Training timestamp (UTC): '+json.loads(cfg.read_text(encoding='utf-8')).get('trained_at_utc','not recorded'))
else: st.info('Severity model not trained yet.')
