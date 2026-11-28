-- Reference distributed schema. The default API uses SQLite, not this database.
CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE sensors(id TEXT PRIMARY KEY,name TEXT NOT NULL,location geometry(Point,4326));
CREATE INDEX sensors_geo ON sensors USING gist(location);
CREATE TABLE observations(event_id TEXT NOT NULL,sensor_id TEXT REFERENCES sensors(id),timestamp TIMESTAMPTZ NOT NULL,volume DOUBLE PRECISION CHECK(volume>=0),speed DOUBLE PRECISION CHECK(speed>=0),pm25 DOUBLE PRECISION CHECK(pm25>=0),synthetic BOOLEAN NOT NULL,PRIMARY KEY(event_id,timestamp));
SELECT create_hypertable('observations','timestamp',if_not_exists=>TRUE);
CREATE INDEX observations_sensor_time ON observations(sensor_id,timestamp DESC);
SELECT add_retention_policy('observations',INTERVAL '90 days',if_not_exists=>TRUE);
