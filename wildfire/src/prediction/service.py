"""Model loading and input validation for severity predictions."""
from pathlib import Path
from functools import lru_cache
import joblib, pandas as pd
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'models/severity_model.joblib'
FEATURES=['latitude','longitude','month','day_of_year_sin','day_of_year_cos','state']

@lru_cache(maxsize=1)
def load_model():
    if not MODEL.is_file(): raise FileNotFoundError(f'Model not found: {MODEL}. Run the training command first.')
    return joblib.load(MODEL)

def predict(latitude:float,longitude:float,month:int,state:str):
    if not -90<=latitude<=90 or not -180<=longitude<=180: raise ValueError('Latitude or longitude is outside valid bounds.')
    if not 1<=month<=12: raise ValueError('Month must be between 1 and 12.')
    import numpy as np
    doy=int(pd.Timestamp(2024,month,15).dayofyear)
    x=pd.DataFrame([{'latitude':latitude,'longitude':longitude,'month':month,'day_of_year_sin':np.sin(2*np.pi*(doy-1)/365.25),'day_of_year_cos':np.cos(2*np.pi*(doy-1)/365.25),'state':state.upper().strip()}])
    model=load_model(); probabilities=model.predict_proba(x[FEATURES])[0]
    return str(model.classes_[int(probabilities.argmax())]),{str(k):float(v) for k,v in zip(model.classes_,probabilities)}
