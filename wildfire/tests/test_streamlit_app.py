from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from sqlalchemy import create_engine
import src.database.repository as repository

ROOT=Path(__file__).resolve().parents[1]
CHILDREN=[
    'app_pages/01_Historical_Explorer.py',
    'app_pages/02_Severity_Explorer.py',
    'app_pages/03_Spread_Scenario.py',
    'app_pages/04_Model_Performance.py',
    'app_pages/05_Data_Management.py',
    'app_pages/06_Analytics.py',
]

@pytest.fixture
def isolated_database(monkeypatch,tmp_path):
    engine=create_engine(f"sqlite:///{(tmp_path/'ui-test.db').as_posix()}")
    monkeypatch.setattr(repository,'get_engine',lambda url=None:engine)
    yield engine
    engine.dispose()

@pytest.mark.parametrize('page',CHILDREN)
def test_streamlit_page_runs_without_exception(page,isolated_database):
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=120).run()
    assert not app.exception
    app.switch_page(page).run()
    assert not app.exception

def test_csv_upload_is_inspected_and_validated(isolated_database):
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=120).run()
    app.switch_page('app_pages/05_Data_Management.py').run()
    csv=b'latitude,longitude,discovery_date,fire_size,state\n39,-105,2024-07-01,12,CO\n'
    app.file_uploader[0].upload('sample.csv',csv).run()
    assert not app.exception
    assert app.json

def test_severity_form_runs_model_and_logs_prediction(isolated_database):
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=120).run()
    app.switch_page('app_pages/02_Severity_Explorer.py').run()
    app.button[0].click().run()
    assert not app.exception
    assert app.success
