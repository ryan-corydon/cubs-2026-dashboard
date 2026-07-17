"""
Run the SQL aggregation pipeline (sql/01 -> 02) against the SQLite
database and export the division standings table to CSV.
"""
import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = "../data/cubs.db"
SQL_DIR = Path("../sql")

con = sqlite3.connect(DB_PATH)

for sql_file in sorted(SQL_DIR.glob("0*.sql")):
    print(f"Running {sql_file.name}...")
    con.executescript(sql_file.read_text())
    con.commit()

df = pd.read_sql("SELECT * FROM division_rankings", con)
df.to_csv("../exports/division_rankings.csv", index=False)
print(f"\ndivision_rankings: {df.shape[0]} rows")
print(df[df["division"] == "National League Central"].to_string(index=False))

full_standings = pd.read_sql("SELECT * FROM team_standings", con)
full_standings.to_csv("../exports/team_standings.csv", index=False)
print(f"\nteam_standings: {full_standings.shape[0]} rows")

con.close()
