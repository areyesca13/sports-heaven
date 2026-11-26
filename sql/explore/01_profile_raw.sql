-- Profile the raw data BEFORE designing core tables.
-- Every answer here becomes a design decision (a key, a constraint, a filter, a type).
-- Run these one at a time in psql / DBeaver / the Neon SQL editor.

-- 1. What got loaded?
SELECT dataset, season, row_count, loaded_at FROM raw.load_log ORDER BY loaded_at DESC;

-- 2. Is (game_id, play_id) really unique? -> decides the core.plays primary key.
SELECT game_id, play_id, COUNT(*)
FROM raw.pbp
GROUP BY 1, 2
HAVING COUNT(*) > 1;

-- 3. Rows that aren't real plays (game start, quarter end, timeouts...). -> decides your play filter.
SELECT play_type, COUNT(*) AS n,
       COUNT(*) FILTER (WHERE epa IS NULL) AS null_epa
FROM raw.pbp
GROUP BY 1
ORDER BY n DESC;

-- 4. Flags arrive as DOUBLE PRECISION 0/1. Confirm they're only 0, 1, or NULL before casting to BOOLEAN.
SELECT 'pass' AS col, pass AS val, COUNT(*) FROM raw.pbp GROUP BY 2
UNION ALL SELECT 'rush', rush, COUNT(*) FROM raw.pbp GROUP BY 2
UNION ALL SELECT 'qb_dropback', qb_dropback, COUNT(*) FROM raw.pbp GROUP BY 2
ORDER BY 1, 2;

-- 5. Do play-by-play team codes all exist in raw.teams? -> decides FK from plays/games to teams.
SELECT DISTINCT p.posteam
FROM raw.pbp p
LEFT JOIN raw.teams t ON t.team_abbr = p.posteam
WHERE p.posteam IS NOT NULL AND t.team_abbr IS NULL;

-- 6. raw.teams has 36 rows but there are 32 teams. What are the extras? (relocations / legacy codes)
SELECT team_abbr, team_name, team_division FROM raw.teams ORDER BY team_division, team_abbr;

-- 7. Starting QBs: every game should have both. -> core.games.home_qb_id NOT NULL?
SELECT game_type,
       COUNT(*) AS games,
       COUNT(*) FILTER (WHERE home_qb_id IS NULL OR away_qb_id IS NULL) AS missing_qb
FROM raw.schedules
GROUP BY 1;

-- 8. Do starting QB ids exist in raw.players? -> FK from games to players.
SELECT s.game_id, s.home_qb_id, s.home_qb_name
FROM raw.schedules s
LEFT JOIN raw.players p ON p.gsis_id = s.home_qb_id
WHERE p.gsis_id IS NULL;

-- 9. How many different QBs started for each team? Your starter-vs-backup sample sizes.
SELECT team, COUNT(DISTINCT qb_id) AS starters_used, COUNT(*) AS games
FROM (
    SELECT home_team AS team, home_qb_id AS qb_id FROM raw.schedules WHERE game_type = 'REG'
    UNION ALL
    SELECT away_team, away_qb_id FROM raw.schedules WHERE game_type = 'REG'
) t
GROUP BY team
ORDER BY starters_used DESC, team;

-- 10. Sanity check: does summing pbp scores reproduce the schedule's final score?
SELECT s.game_id, s.home_score, MAX(p.total_home_score) AS pbp_home_score
FROM raw.schedules s
JOIN raw.pbp p USING (game_id)
GROUP BY s.game_id, s.home_score
HAVING s.home_score <> MAX(p.total_home_score);
