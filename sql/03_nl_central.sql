-- NL Central-only standings, for the dashboard's division-focused
-- table and chart (avoids cluttering them with all 30 teams).
DROP TABLE IF EXISTS nl_central_standings;
CREATE TABLE nl_central_standings AS
SELECT
    dr.division_rank,
    dr.team_id,
    dr.team_name,
    dr.abbreviation,
    dr.wins,
    dr.losses,
    dr.win_pct,
    dr.games_back,
    dr.run_differential,
    dr.pyth_win_pct,
    so.division_win_pct,
    so.playoff_pct,
    so.world_series_pct
FROM division_rankings dr
JOIN season_odds so ON so.team_id = dr.team_id
WHERE dr.division = 'National League Central'
ORDER BY dr.division_rank;
