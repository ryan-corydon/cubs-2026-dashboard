-- Division standings with rank and games-back-of-leader, computed
-- directly from win_pct rather than trusting the scraped GB string.
DROP TABLE IF EXISTS division_rankings;
CREATE TABLE division_rankings AS
WITH ranked AS (
    SELECT
        *,
        RANK() OVER (PARTITION BY division ORDER BY win_pct DESC) AS division_rank,
        MAX(wins) OVER (PARTITION BY division) - wins
            AS games_back_wins,
        losses - MIN(losses) OVER (PARTITION BY division)
            AS games_back_losses
    FROM team_standings
)
SELECT
    team_id,
    team_name,
    abbreviation,
    division,
    league,
    wins,
    losses,
    win_pct,
    run_differential,
    pyth_win_pct,
    division_rank,
    ROUND((games_back_wins + games_back_losses) / 2.0, 1) AS games_back
FROM ranked
ORDER BY division, division_rank;
