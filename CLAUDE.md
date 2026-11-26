# Project context for Claude

## Goal
SQL-first NFL analytics project. Quantify how essential each starting QB is to his team and whether teams use their QB well. Compare team EPA/play, point differential and win rate in games with the starter vs. backups, adjusted for opponent strength. Final outputs: a cloud-hosted Postgres database, an interactive Streamlit dashboard, and plain-language findings for non-technical readers.

**The user wants to focus on and learn SQL.** Keep transformations in SQL (raw → core → mart), not pandas. Python only moves data. Collaborate on schema design table by table instead of writing it all at once.

## Decisions made
- Data source: nflverse through `nflreadpy` (play-by-play with EPA/xpass/CPOE; schedules include starting QB ids `home_qb_id`/`away_qb_id`).
- Seasons: start with 2025 only, then expand to 2021–2025.
- Schemas: `raw` (as downloaded, loaded by `etl/load_raw.py`), `core` (clean relational model), `mart` (analytics views for the dashboard).
- Play-by-play is trimmed to 109 of ~372 columns (`PBP_COLUMNS` in the loader) so 5 seasons fit a free 0.5 GB cloud DB.
- Hosting: Neon (or Supabase) free tier recommended; any Postgres via `DATABASE_URL` in `.env`.
- Key modeling idea: a `team_games` grain (each game appears as 2 rows, one per team) for win rate, point differential and starter splits.

## Analysis definitions (to finalize)
- EPA/play: pass + rush plays, excluding kneels and spikes; optionally exclude garbage time (wp < 0.1 or > 0.9).
- Opponent adjustment: adjusted EPA = raw EPA − (opponent's EPA allowed − league average), using leave-one-out averages (exclude the game being measured).
- QB essentialness: with/without-starter gap in adjusted EPA/play and point differential. Backup samples are small, so show sample sizes and confidence intervals.
- Is the team using the QB well? Compare QB efficiency (EPA/dropback, CPOE) with early-down neutral-situation pass rate over expected (`pass_oe`).

## Roadmap / status
1. [x] Scaffold: loader, schemas, profiling queries (branch `rebuild`)
2. [ ] Create a Postgres DB, set `.env`, run `python etl/load_raw.py --seasons 2025`
3. [ ] Run `sql/explore/01_profile_raw.sql` and use the results to design `core`
4. [ ] Core DDL + raw→core transforms: teams, players, player_team_seasons, games, plays
5. [ ] Mart views: team_games, opponent-adjusted efficiency, QB with/without splits, pass rate over expected
6. [ ] Scale to 2021–2025; indexes, EXPLAIN ANALYZE
7. [ ] Streamlit dashboard (`app/`), deployed with a read-only DB role
8. [ ] Findings write-ups (`findings/`)

## Notes
- The loader was tested offline against real 2025 data but has not yet been run against a live database.
- Many pbp flags (pass, rush, success, ...) arrive as DOUBLE 0/1; cast to BOOLEAN in core.
- raw.teams has 36 rows (legacy codes included) for 32 teams.
