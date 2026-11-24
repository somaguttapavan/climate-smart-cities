import streamlit as st
import json
from src.prediction.service import predict
from src.database.repository import record_prediction
st.title('Reported incident severity scenario')
st.warning('Predicts final size severity conditional on a fire being reported. It does not estimate ignition probability, community risk, or emergency conditions.')
with st.form('predict'):
    a,b=st.columns(2); lat=a.number_input('Latitude',min_value=-90.0,max_value=90.0,value=39.0); lon=b.number_input('Longitude',min_value=-180.0,max_value=180.0,value=-105.0)
    c,d=st.columns(2); month=c.selectbox('Month',range(1,13),index=6); state=d.text_input('US state code',value='CO',max_chars=2)
    submit=st.form_submit_button('Estimate reported size severity')
if submit:
    try:
        label,probs=predict(lat,lon,month,state); st.subheader(label); st.bar_chart(probs,alt='Estimated class probabilities for reported fire size severity')
        record_prediction(lat,lon,month,state,label,json.dumps(probs)); st.success('Scenario saved to the local prediction log.')
    except Exception as e: st.error(str(e))
