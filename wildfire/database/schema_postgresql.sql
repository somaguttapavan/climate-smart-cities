-- Create the database once as a PostgreSQL administrator, then connect to it
-- and run this script. The Streamlit Data Management page can also initialize
-- the compatible schema through SQLAlchemy.
CREATE TABLE IF NOT EXISTS wildfire_observations (
  id BIGSERIAL PRIMARY KEY, latitude DOUBLE PRECISION NOT NULL CHECK(latitude BETWEEN -90 AND 90),
  longitude DOUBLE PRECISION NOT NULL CHECK(longitude BETWEEN -180 AND 180), observation_date TEXT,
  temperature DOUBLE PRECISION, humidity DOUBLE PRECISION, wind_speed DOUBLE PRECISION,
  wind_direction DOUBLE PRECISION, rainfall DOUBLE PRECISION, fire_radiative_power DOUBLE PRECISION,
  source TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS risk_predictions (
  id BIGSERIAL PRIMARY KEY, created_at TEXT NOT NULL, latitude DOUBLE PRECISION NOT NULL,
  longitude DOUBLE PRECISION NOT NULL, month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
  state TEXT NOT NULL, predicted_risk TEXT NOT NULL, probabilities TEXT NOT NULL, model_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS spread_estimations (
  id BIGSERIAL PRIMARY KEY, source_fire_id BIGINT REFERENCES wildfire_observations(id),
  created_at TEXT NOT NULL, latitude DOUBLE PRECISION NOT NULL, longitude DOUBLE PRECISION NOT NULL,
  estimated_direction DOUBLE PRECISION, estimated_area DOUBLE PRECISION, estimation_details TEXT NOT NULL,
  model_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS model_training_history (
  id BIGSERIAL PRIMARY KEY, model_name TEXT NOT NULL, dataset_name TEXT NOT NULL,
  training_date TEXT NOT NULL, accuracy DOUBLE PRECISION, precision DOUBLE PRECISION,
  recall DOUBLE PRECISION, f1_score DOUBLE PRECISION, roc_auc DOUBLE PRECISION,
  model_path TEXT, status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dataset_history (
  id BIGSERIAL PRIMARY KEY, dataset_name TEXT NOT NULL, source TEXT NOT NULL,
  record_count BIGINT NOT NULL CHECK(record_count >= 0), upload_date TEXT NOT NULL,
  processing_status TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_observations_location ON wildfire_observations(latitude, longitude);
CREATE INDEX IF NOT EXISTS idx_risk_predictions_created ON risk_predictions(created_at);
