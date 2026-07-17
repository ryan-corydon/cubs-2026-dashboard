-- Unified team standings: record + run differential + Pythagorean
-- win expectancy (the strength metric the season simulator uses).
DROP TABLE IF EXISTS team_standings;
CREATE TABLE team_standings AS
SELECT
    r.team_id,
    r.team_name,
    r.abbreviation,
    r.division,
    r.league,
    s.wins,
    s.losses,
    s.win_pct,
    r.games_played,
    r.runs_scored,
    r.runs_allowed,
    (r.runs_scored - r.runs_allowed)                                    AS run_differential,
    ROUND(
        POWER(r.runs_scored, 1.83)
        / (POWER(r.runs_scored, 1.83) + POWER(r.runs_allowed, 1.83)), 4
    )                                                                    AS pyth_win_pct
FROM team_runs r
JOIN standings_raw s ON s.team_name = r.team_name;
