# 2026 Chicago Cubs Dashboard

A SQL + Python + Power BI dashboard tracking the Cubs' 2026 season: live standings, player ratings, and a Monte Carlo simulation of the Cubs' odds to win the NL Central and the World Series.

## What it answers

- Where do the Cubs actually stand in the NL Central, in real terms (record, run differential, Pythagorean win expectancy)?
- How good is this roster, using real advanced stats (WAR, OPS+, ERA+, FIP) — not just batting average and ERA?
- What's the Cubs' realistic path to the postseason, and what are their actual odds to win the division or the World Series?

## Data

Pulled from the official MLB Stats API (standings, schedule, roster) and Baseball-Reference via [`pybaseball`](https://github.com/jldbc/pybaseball) (advanced player stats, bWAR). All real, current 2026 season data — refreshed by re-running the pipeline, not auto-updating live.

## Pipeline

1. **Python** (`notebooks/01_pull_data.py`) — pulls standings, all 30 teams' runs scored/allowed, the full 2452-game league schedule (played + remaining), the Cubs roster, and Cubs hitter/pitcher stats + WAR.
2. **SQL** (`sql/*.sql`, run via `02_build_database.py` / `03_run_sql_aggregation.py`) — loads raw data into SQLite, computes run differential and Pythagorean win expectancy per team, and ranks each division.
3. **Python / data science** (`04_simulate_season.py`) — a 5,000-iteration Monte Carlo simulation: team strength = blend of actual and Pythagorean win%, remaining games simulated via the log5 formula, then the full real MLB playoff bracket (Wild Card → Division Series → Championship Series → World Series) simulated game-by-game to get each team's odds.
4. **Python** (`05_player_ratings.py`) — builds clean hitter (AVG/OBP/SLG/OPS/OPS+/WAR) and pitcher (ERA/WHIP/FIP/ERA+/WAR) rating tables for the current Cubs roster.
5. **Power BI** — interactive dashboard built from the exported tables.

## Key numbers (as of this pull)

- Cubs are **54-42**, 5 games back of Milwaukee in the NL Central, with a Pythagorean win% (.552) slightly below their actual win% (.563) — they've outperformed their run differential a bit.
- Simulation: **~3% to win the NL Central**, **~88% to make the playoffs** (as a wild card), **~3% to win the World Series**.
- Pete Crow-Armstrong leads the roster at **5.84 WAR**; Shota Imanaga leads full-time starters in innings.

## Repo structure

```
data/          raw pulled data (gitignored) + SQLite database
sql/           the actual SQL aggregation logic
notebooks/     pipeline scripts, run in order (01 -> 05)
exports/       final CSVs, ready for Power BI import
powerbi/       Power BI project (.pbip)
```

## Reproducing this

```
python -m venv venv
venv\Scripts\pip install pybaseball pandas numpy scikit-learn matplotlib seaborn pyarrow requests
cd notebooks
python 01_pull_data.py
python 02_build_database.py
python 03_run_sql_aggregation.py
python 04_simulate_season.py
python 05_player_ratings.py
```

## Tools

SQL (SQLite) · Python (pandas, numpy, pybaseball) · Power BI
