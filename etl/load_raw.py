"""Download nflverse data and load it, untransformed, into the `raw` schema.

Python's only job is moving data. Every cleaning/modeling step happens in SQL (raw -> core -> mart).

    python etl/load_raw.py --seasons 2025
    python etl/load_raw.py --seasons 2021-2025
    python etl/load_raw.py --seasons 2025 --datasets pbp schedules

Seasonal tables are reloaded per season (DELETE that season, then COPY), so re-running is safe.
Non-seasonal tables (teams, players) are truncated and fully reloaded.
"""
import argparse
import io
from pathlib import Path

import nflreadpy as nfl
import polars as pl
from psycopg import sql

from db import connect

SCHEMAS_SQL = Path(__file__).resolve().parent.parent / "sql" / "00_schemas.sql"

# Play-by-play has ~370 columns. We keep the ones the analysis needs so 5 seasons fit
# comfortably in a free-tier cloud database (~0.5 GB). Add columns here if you need more.
PBP_COLUMNS = [
    # identity / game context
    "play_id", "game_id", "season", "season_type", "week", "game_date",
    "home_team", "away_team", "posteam", "posteam_type", "defteam",
    # situation
    "qtr", "down", "ydstogo", "yardline_100", "side_of_field", "goal_to_go", "time",
    "quarter_seconds_remaining", "half_seconds_remaining", "game_seconds_remaining", "game_half",
    "drive", "fixed_drive", "fixed_drive_result", "series", "series_success",
    "posteam_score", "defteam_score", "score_differential",
    "posteam_score_post", "defteam_score_post", "total_home_score", "total_away_score",
    # what happened
    "play_type", "desc", "yards_gained", "shotgun", "no_huddle",
    "qb_dropback", "qb_kneel", "qb_spike", "qb_scramble",
    "pass_length", "pass_location", "air_yards", "yards_after_catch", "run_location", "run_gap",
    "pass", "rush", "play", "special", "first_down", "pass_attempt", "rush_attempt",
    "complete_pass", "incomplete_pass", "interception", "sack", "touchdown",
    "pass_touchdown", "rush_touchdown", "fumble", "fumble_lost",
    "third_down_converted", "third_down_failed", "fourth_down_converted", "fourth_down_failed",
    "field_goal_attempt", "field_goal_result", "punt_attempt",
    "two_point_attempt", "two_point_conv_result", "timeout",
    "penalty", "penalty_team", "penalty_yards", "penalty_type",
    "play_deleted", "aborted_play",
    # players (passer_id/rusher_id/receiver_id also credit scrambles & sacks to the QB)
    "passer_player_id", "passer_player_name", "receiver_player_id", "receiver_player_name",
    "rusher_player_id", "rusher_player_name", "passer_id", "rusher_id", "receiver_id",
    "passing_yards", "receiving_yards", "rushing_yards",
    # models: expected points, win probability, completion & pass-rate expectations
    "ep", "epa", "air_epa", "yac_epa", "qb_epa", "xyac_epa", "success",
    "wp", "def_wp", "wpa", "vegas_wp", "vegas_wpa",
    "cp", "cpoe", "xpass", "pass_oe",
]

# dataset name -> (loader, is_seasonal)
DATASETS = {
    "teams":     (lambda s: nfl.load_teams(), False),
    "players":   (lambda s: nfl.load_players(), False),
    "schedules": (lambda s: nfl.load_schedules(seasons=s), True),
    "rosters":   (lambda s: nfl.load_rosters(seasons=s), True),
    "pbp":       (lambda s: load_pbp(s), True),
}


def load_pbp(seasons: list[int]) -> pl.DataFrame:
    df = nfl.load_pbp(seasons=seasons)
    missing = [c for c in PBP_COLUMNS if c not in df.columns]
    if missing:
        print(f"  warning: pbp columns not found, skipped: {missing}")
    return df.select([c for c in PBP_COLUMNS if c in df.columns])


def pg_type(dtype: pl.DataType) -> str:
    if dtype in (pl.Int8, pl.Int16, pl.Int32, pl.UInt8, pl.UInt16):
        return "INTEGER"
    if dtype in (pl.Int64, pl.UInt32, pl.UInt64):
        return "BIGINT"
    if dtype in (pl.Float32, pl.Float64):
        return "DOUBLE PRECISION"
    if dtype == pl.Boolean:
        return "BOOLEAN"
    if dtype == pl.Date:
        return "DATE"
    if isinstance(dtype, pl.Datetime):
        return "TIMESTAMP"
    return "TEXT"


def parse_seasons(text: str) -> list[int]:
    if "-" in text:
        start, end = (int(x) for x in text.split("-"))
        return list(range(start, end + 1))
    return [int(x) for x in text.split(",")]


def load(conn, name: str, df: pl.DataFrame, seasons: list[int] | None) -> None:
    table = sql.Identifier("raw", name)
    cols = sql.SQL(", ").join(
        sql.SQL("{} {}").format(sql.Identifier(c), sql.SQL(pg_type(t))) for c, t in df.schema.items()
    )
    conn.execute(sql.SQL("CREATE TABLE IF NOT EXISTS {} ({})").format(table, cols))

    if seasons is None:
        conn.execute(sql.SQL("TRUNCATE {}").format(table))
    else:
        conn.execute(sql.SQL("DELETE FROM {} WHERE season = ANY(%s)").format(table), [seasons])

    buf = io.BytesIO()
    df.write_csv(buf)
    col_list = sql.SQL(", ").join(sql.Identifier(c) for c in df.columns)
    copy = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT csv, HEADER true)").format(table, col_list)
    with conn.cursor() as cur, cur.copy(copy) as cp:
        cp.write(buf.getvalue())

    counts = (df.group_by("season").len().iter_rows() if seasons is not None else [(None, df.height)])
    for season, n in counts:
        conn.execute("INSERT INTO raw.load_log (dataset, season, row_count) VALUES (%s, %s, %s)",
                     [name, season, n])
    print(f"  raw.{name}: {df.height:,} rows x {df.width} cols")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seasons", default="2025", help="e.g. 2025, 2021-2025, or 2023,2025")
    ap.add_argument("--datasets", nargs="+", default=list(DATASETS), choices=list(DATASETS))
    args = ap.parse_args()
    seasons = parse_seasons(args.seasons)

    with connect() as conn:
        conn.execute(SCHEMAS_SQL.read_text(encoding="utf-8"))  # ensure raw schema + load_log exist
        for name in args.datasets:
            loader, seasonal = DATASETS[name]
            print(f"downloading {name} ...")
            df = loader(seasons)
            load(conn, name, df, seasons if seasonal else None)
            conn.commit()
    print("done")


if __name__ == "__main__":
    main()
