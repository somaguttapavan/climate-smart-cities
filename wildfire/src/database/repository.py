"""Small SQLite-first persistence layer; PostgreSQL is supported by DATABASE_URL."""
from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from config import settings

def get_engine(url: str|None=None)->Engine:
    default_path=(settings.project_root/'data'/'wildfire.db').as_posix()
    return create_engine(url or settings.database_url or f"sqlite:///{default_path}",future=True)

def initialize(engine:Engine|None=None)->None:
    e=engine or get_engine()
    identity="BIGSERIAL PRIMARY KEY" if e.dialect.name=='postgresql' else "INTEGER PRIMARY KEY AUTOINCREMENT"
    with e.begin() as c:
        statements=[
          f"CREATE TABLE IF NOT EXISTS wildfire_observations (id {identity}, latitude DOUBLE PRECISION NOT NULL CHECK(latitude BETWEEN -90 AND 90), longitude DOUBLE PRECISION NOT NULL CHECK(longitude BETWEEN -180 AND 180), observation_date TEXT, temperature DOUBLE PRECISION, humidity DOUBLE PRECISION, wind_speed DOUBLE PRECISION, wind_direction DOUBLE PRECISION, rainfall DOUBLE PRECISION, fire_radiative_power DOUBLE PRECISION, source TEXT NOT NULL, created_at TEXT NOT NULL)",
          f"CREATE TABLE IF NOT EXISTS risk_predictions (id {identity}, created_at TEXT NOT NULL, latitude DOUBLE PRECISION NOT NULL CHECK(latitude BETWEEN -90 AND 90), longitude DOUBLE PRECISION NOT NULL CHECK(longitude BETWEEN -180 AND 180), month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12), state TEXT NOT NULL, predicted_risk TEXT NOT NULL, probabilities TEXT NOT NULL, model_version TEXT NOT NULL)",
          f"CREATE TABLE IF NOT EXISTS spread_estimations (id {identity}, source_fire_id BIGINT REFERENCES wildfire_observations(id), created_at TEXT NOT NULL, latitude DOUBLE PRECISION NOT NULL, longitude DOUBLE PRECISION NOT NULL, estimated_direction DOUBLE PRECISION, estimated_area DOUBLE PRECISION, estimation_details TEXT NOT NULL, model_version TEXT NOT NULL)",
          f"CREATE TABLE IF NOT EXISTS model_training_history (id {identity}, model_name TEXT NOT NULL, dataset_name TEXT NOT NULL, training_date TEXT NOT NULL, accuracy DOUBLE PRECISION, precision DOUBLE PRECISION, recall DOUBLE PRECISION, f1_score DOUBLE PRECISION, roc_auc DOUBLE PRECISION, model_path TEXT, status TEXT NOT NULL)",
          f"CREATE TABLE IF NOT EXISTS dataset_history (id {identity}, dataset_name TEXT NOT NULL, source TEXT NOT NULL, record_count INTEGER NOT NULL, upload_date TEXT NOT NULL, processing_status TEXT NOT NULL)",
        ]
        for statement in statements: c.execute(text(statement))
        c.execute(text("CREATE INDEX IF NOT EXISTS idx_observations_location ON wildfire_observations(latitude,longitude)"))
        c.execute(text("CREATE INDEX IF NOT EXISTS idx_risk_predictions_created ON risk_predictions(created_at)"))

def record_prediction(latitude:float,longitude:float,month:int,state:str,severity:str,probabilities:str,engine:Engine|None=None)->None:
    e=engine or get_engine(); initialize(e)
    with e.begin() as c:
        c.execute(text("INSERT INTO risk_predictions(created_at,latitude,longitude,month,state,predicted_risk,probabilities,model_version) VALUES(:d,:lat,:lon,:m,:s,:y,:p,:v)"),{'d':datetime.now(timezone.utc).isoformat(),'lat':latitude,'lon':longitude,'m':month,'s':state,'y':severity,'p':probabilities,'v':'severity-2020-2024-v1'})

def recent_predictions(limit:int=100,engine:Engine|None=None):
    e=engine or get_engine(); initialize(e)
    with e.connect() as c: return c.execute(text("SELECT * FROM risk_predictions ORDER BY id DESC LIMIT :n"),{'n':limit}).mappings().all()
