"""
Load the season_odds table (produced by the simulator) into the
SQLite database and run the NL Central-only aggregation, which joins
standings with simulated odds -- this has to run after the simulator
since it depends on season_odds.csv existing.
"""
import sqlite3
import pandas as pd

DB_PATH = "../data/cubs.db"

season_odds = pd.read_csv("../exports/season_odds.csv")

con = sqlite3.connect(DB_PATH)
season_odds.to_sql("season_odds", con, if_exists="replace", index=False)

sql = open("../sql/03_nl_central.sql").read()
con.executescript(sql)
con.commit()

df = pd.read_sql("SELECT * FROM nl_central_standings", con)
df.to_csv("../exports/nl_central_standings.csv", index=False)
print(f"nl_central_standings: {df.shape[0]} rows")
print(df.to_string(index=False))

# Cubs' path-to-the-World-Series, as a 4-stage table for a simple bar chart.
cubs = season_odds[season_odds["team_id"] == 112].iloc[0]
funnel = pd.DataFrame([
    {"stage": "1. Win NL Central", "probability": cubs["division_win_pct"]},
    {"stage": "2. Make Playoffs", "probability": cubs["playoff_pct"]},
    {"stage": "3. Win NL Pennant", "probability": cubs["league_champ_pct"]},
    {"stage": "4. Win World Series", "probability": cubs["world_series_pct"]},
])
funnel.to_csv("../exports/cubs_odds_funnel.csv", index=False)
print(f"\ncubs_odds_funnel:\n{funnel.to_string(index=False)}")

con.close()
