import json
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
ROOT=Path(__file__).resolve().parents[1]; st.title('Model performance')
p=ROOT/'data/reports/phase_5_model_evaluation.json'
if not p.exists(): st.info('Train the model first.'); st.stop()
r=json.loads(p.read_text(encoding='utf-8')); m=r['test_metrics']; a,b,c=st.columns(3); a.metric('Accuracy',f"{m['accuracy']:.3f}"); b.metric('Balanced accuracy',f"{m['balanced_accuracy']:.3f}"); c.metric('Macro F1',f"{m['macro_f1']:.3f}")
st.write('Selected model:',r['selected_model']); st.json(r['validation_candidates']); st.subheader('2024 held-out confusion matrix'); cm=pd.DataFrame(m['confusion_matrix'],index=r['classes'],columns=r['classes']); st.dataframe(cm); st.bar_chart(cm,alt='Counts of correct and incorrect severity class predictions')
st.subheader('Class report'); report=pd.DataFrame(m['classification_report']).T; st.dataframe(report)
st.warning(f"The 2024 test set is strongly imbalanced. Extreme-class recall is {report.loc['Extreme','recall']:.1%}; overall accuracy can look high while rare large-fire classes are missed. Do not use this model for operational decisions.")
st.warning(r['warning'])
