# sports-heaven

NFL quarterback value analytics: how much does each team depend on its starting QB, and is the team using him well?

Built SQL-first on PostgreSQL with nflverse play-by-play data, served through a Streamlit dashboard.

## Layout

```
sql/
  00_schemas.sql        raw / core / mart schemas + load log
  explore/              profiling queries run against raw data before modeling
etl/
  load_raw.py           download nflverse -> raw.* (no transformations)
  run_sql.py            run sql/*.sql files in order
  db.py                 connection helper (reads DATABASE_URL)
app/                    Streamlit dashboard (later)
findings/               plain-language write-ups (later)
```

**Data flow:** nflverse → `raw` (as downloaded) → `core` (clean relational model, built in SQL) → `mart` (analytics views) → Streamlit.

## Setup

1. Get a Postgres database, using either option:
   - **Cloud (simplest):** create a free project at [neon.tech](https://neon.tech) and copy the connection string.
   - **Local:** install PostgreSQL 17 (`winget install PostgreSQL.PostgreSQL.17`) and `CREATE DATABASE nfl;`
2. Install the Python dependencies and configure the connection:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env      # then edit DATABASE_URL
   ```
3. Load a season:
   ```
   python etl/load_raw.py --seasons 2025
   ```
   Later: `--seasons 2021-2025`. Re-running a season replaces it.

## Raw tables

| table | grain | notes |
|---|---|---|
| `raw.pbp` | one row per play | 109 curated columns out of ~370; ~49k rows/season |
| `raw.schedules` | one row per game | includes starting QBs (`home_qb_id`, `away_qb_id`) |
| `raw.rosters` | player × team × season | |
| `raw.players` | one row per player (all-time) | `gsis_id` matches pbp player ids |
| `raw.teams` | one row per team code | includes legacy codes |
