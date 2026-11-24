from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
from src.data_access import read_clean_data
ROOT=Path(__file__).resolve().parents[1]; st.title('Historical fire analytics')
p=ROOT/'data/processed/fpa_fod_2020_2024_clean.csv'
if not p.exists(): st.info('Run preprocessing first.'); st.stop()
df=read_clean_data(p); df['fire_year']=pd.to_numeric(df.fire_year,errors='coerce'); df['month']=pd.to_numeric(df.month,errors='coerce')
annual=df.groupby('fire_year').size().rename('Reports').reset_index(); monthly=df.groupby('month').size().rename('Reports').reset_index(); bystate=df.state.value_counts().head(20).rename_axis('State').reset_index(name='Reports')
a,b=st.columns(2); a.plotly_chart(px.bar(annual,x='fire_year',y='Reports',title='Reported incidents by year'),width='stretch',alt='Reported incident counts by year'); b.plotly_chart(px.bar(monthly,x='month',y='Reports',title='Reported incidents by discovery month'),width='stretch',alt='Reported incident counts by month')
st.plotly_chart(px.bar(bystate,x='Reports',y='State',orientation='h',title='Most frequent reported states'),width='stretch',alt='Twenty most frequent state reporting codes')
size_data=df.loc[df.fire_size.gt(0)&df.fire_size_class.notna(),['fire_size','fire_size_class']].copy()
size_data['fire_size_class']=size_data.fire_size_class.astype(str)
size_classes=[c for c in list('ABCDEFG') if c in set(size_data.fire_size_class)]
size_plot=pd.concat([g.sample(n=min(5000,len(g)),random_state=42) for _,g in size_data.groupby('fire_size_class')]) if len(size_data) else size_data
st.subheader('Final reported fire size by official size class')
st.caption('Each box shows the distribution of reported final acres within the USDA size class. The vertical axis is logarithmic; zero-acre records are excluded because log scales cannot display zero.')
size_fig=px.box(size_plot,x='fire_size_class',y='fire_size',category_orders={'fire_size_class':size_classes},log_y=True,points=False,labels={'fire_size_class':'Official fire-size class','fire_size':'Final reported size (acres)'},title='Final reported size by class · logarithmic acres')
size_fig.update_layout(height=460)
st.plotly_chart(size_fig,width='stretch',alt='Box plot of final reported fire size in acres for each official class, with a logarithmic vertical axis')
st.info('This source has no joined weather, FRP, terrain, or vegetation variables. Environmental comparisons are not supported by these local records.')
