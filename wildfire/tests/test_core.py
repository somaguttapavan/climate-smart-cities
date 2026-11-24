import json
import pytest
import pandas as pd
from sqlalchemy import create_engine
from src.spread.scenario import ellipse_scenario
from src.database.repository import initialize,record_prediction,recent_predictions
from src.training.train_severity import severity
from src.prediction.service import predict
from src.preprocessing.validation import validate_upload
from src.preprocessing.cleaning import clean_fpa_fod
from src.data_collection.import_india_detections import normalize as normalize_india
import plotly.express as px

def test_severity_bands():
    assert list(severity([1,50,500,2000]).astype(str))==['Low','Moderate','High','Extreme']

def test_severity_missing():
    assert pd.isna(severity([None])[0])

def test_ellipse_grows_and_centers():
    ring,meta=ellipse_scenario(39,-105,2,10,0,90)
    assert len(ring)==120 and meta['head_distance_m']==1200
    assert abs(ring.latitude.mean()-39)<0.001

def test_ellipse_rejects_negative():
    with pytest.raises(ValueError): ellipse_scenario(39,-105,-1,10)

def test_prediction_rejects_invalid_inputs_before_loading_model():
    with pytest.raises(ValueError): predict(95,-105,7,'CO')
    with pytest.raises(ValueError): predict(39,-105,13,'CO')

def test_saved_model_prediction():
    from src.prediction.service import MODEL
    if not MODEL.exists(): pytest.skip('Model has not been trained yet')
    label,probs=predict(39,-105,7,'CO')
    assert label in {'Low','Moderate','High','Extreme'}
    assert abs(sum(probs.values())-1)<1e-6

def test_upload_validation_catches_missing_and_bad_coordinates():
    assert not validate_upload(pd.DataFrame({'latitude':[1]}))['valid']
    df=pd.DataFrame({'latitude':[95],'longitude':[0],'discovery_date':['2024-01-01'],'fire_size':[1],'state':['CO']})
    assert validate_upload(df)['invalid_coordinate_rows']==1

def test_plotly_map_builds_from_real_coordinate_columns():
    df=pd.DataFrame({'latitude':[39.0],'longitude':[-105.0],'state':['CO']})
    fig=px.scatter_map(df,lat='latitude',lon='longitude',hover_name='state')
    assert fig.data and list(fig.data[0].lat)==[39.0]

def test_cleaning_removes_invalid_coordinate(tmp_path):
    source=tmp_path/'source.csv'
    pd.DataFrame({'fod_id':[1,2],'fire_year':[2021,2021],'discovery_date':[1609459200000,1609459200000],'discovery_doy':[1,1],'fire_size':[1,2],'latitude':[39,95],'longitude':[-105,-105],'state':['CO','CO']}).to_csv(source,index=False)
    cleaned,report=clean_fpa_fod(source,tmp_path/'clean.csv',tmp_path/'quality.json',tmp_path/'transformer.joblib')
    assert len(cleaned)==1 and report['invalid_coordinate_rows_removed']==1

def test_sqlite_repository_round_trip():
    engine=create_engine('sqlite:///:memory:')
    initialize(engine); record_prediction(39,-105,7,'CO','Low',json.dumps({'Low':.8}),engine)
    rows=recent_predictions(engine=engine)
    assert len(rows)==1 and rows[0]['predicted_risk']=='Low'

def test_india_import_normalizes_and_filters_to_country(tmp_path,monkeypatch):
    import src.data_collection.import_india_detections as importer
    source=tmp_path/'firms.csv'
    pd.DataFrame({'latitude':[22.5,39.0,20.0],'longitude':[79.0,77.0,79.0],
                  'acq_date':['2024-04-01','2024-04-02','bad-date'],
                  'satellite':['N20','N20','N20'],'confidence':['h','n','l'],'frp':[10,3,2]}).to_csv(source,index=False)
    monkeypatch.setattr(importer,'OUT',tmp_path/'processed.csv')
    monkeypatch.setattr(importer,'META',tmp_path/'metadata.json')
    data,meta=normalize_india(source,'NASA FIRMS test export')
    assert len(data)==1 and data.iloc[0].country=='India'
    assert meta['record_count']==1 and meta['dropped_invalid_or_out_of_country_rows']==2
    assert (tmp_path/'metadata.json').exists()

def test_india_import_rejects_missing_coordinates(tmp_path):
    source=tmp_path/'bad.csv'
    pd.DataFrame({'lat':[22.5],'acq_date':['2024-01-01']}).to_csv(source,index=False)
    with pytest.raises(ValueError,match='missing required columns'):
        normalize_india(source,'test')


