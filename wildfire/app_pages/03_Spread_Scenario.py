import streamlit as st
import plotly.express as px
from src.spread.scenario import ellipse_scenario
st.title('Illustrative spread geometry')
st.warning('This is a user-input ellipse scenario for visualization only. It is not a physical fire-behavior model, calibrated forecast, or emergency guidance.')
a,b,c=st.columns(3); lat=a.number_input('Origin latitude',value=39.0); lon=b.number_input('Origin longitude',value=-105.0); hours=c.slider('Hours',1,24,6)
d,e,f=st.columns(3); rate=d.slider('Assumed head spread rate (m/min)',0,100,10); wind=e.slider('Wind speed (km/h)',0,100,20); direction=f.slider('Wind direction (degrees)',0,359,0)
ring,info=ellipse_scenario(lat,lon,hours,rate,wind,direction); st.metric('Illustrative head distance',f"{info['head_distance_m']/1000:.2f} km")
fig=px.line_map(ring,lat='latitude',lon='longitude',height=600,map_style='carto-positron',title='User-input spread ellipse')
fig.add_scattermap(lat=[lat],lon=[lon],mode='markers',name='Origin'); st.plotly_chart(fig,width='stretch',alt='Illustrative user-input spread ellipse around the selected origin'); st.caption(info['disclaimer'])
