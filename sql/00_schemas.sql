-- Three layers, a standard warehouse pattern:
--   raw  : nflverse data exactly as downloaded (wide, loosely typed). Rebuilt by etl/load_raw.py.
--   core : clean relational model. One grain per table, real keys and constraints. Built with SQL.
--   mart : analytics views and materialized views that the Streamlit dashboard reads.
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS mart;

-- One row per dataset/season load, so you can always see what's in the database.
CREATE TABLE IF NOT EXISTS raw.load_log (
    load_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset     TEXT        NOT NULL,
    season      SMALLINT,               -- NULL for non-seasonal datasets (teams, players)
    row_count   INTEGER     NOT NULL,
    loaded_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
