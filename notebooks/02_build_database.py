"""
Load the raw pulled CSVs into a SQLite database so the standings/
Pythagorean aggregation logic lives in real SQL.
"""
import sqlite3
import pandas as pd

DB_PATH = "../data/cubs.db"

teams = pd.read_csv("../data/teams.csv")
standings = pd.read_csv("../data/standings_raw.csv")
team_runs = pd.read_csv("../data/team_runs.csv")
schedule = pd.read_csv("../data/schedule.csv")
roster = pd.read_csv("../data/cubs_roster.csv")

con = sqlite3.connect(DB_PATH)
teams.to_sql("teams", con, if_exists="replace", index=False)
standings.to_sql("standings_raw", con, if_exists="replace", index=False)
team_runs.to_sql("team_runs", con, if_exists="replace", index=False)
schedule.to_sql("schedule", con, if_exists="replace", index=False)
roster.to_sql("cubs_roster", con, if_exists="replace", index=False)
con.commit()

print("Tables loaded:")
for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
    print(" -", row[0])
con.close()
