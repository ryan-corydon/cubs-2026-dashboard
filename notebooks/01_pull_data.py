"""
Pull all raw 2026 MLB data needed for the dashboard:
- Current standings (all divisions)
- Team-level runs scored/allowed for all 30 teams (Pythagorean inputs)
- Full 2026 regular-season schedule, league-wide (played + remaining games)
- Cubs active roster
- Cubs hitter stats (Baseball-Reference slash line + bWAR)
- Cubs pitcher stats (Baseball-Reference stats + bWAR, includes ERA+)
"""
import time
from datetime import date
import requests
import pandas as pd
import pybaseball as pb

pb.cache.enable()

SEASON = 2026
CUBS_TEAM_ID = 112
DATA_DIR = "../data"

# ============================================================
# Team list + abbreviations (MLB Stats API)
# ============================================================
teams_resp = requests.get(
    "https://statsapi.mlb.com/api/v1/teams", params={"sportId": 1, "season": SEASON}
).json()["teams"]
teams_df = pd.DataFrame([
    {
        "team_id": t["id"],
        "name": t["name"],
        "abbreviation": t["abbreviation"],
        "division": t["division"]["name"],
        "league": t["league"]["name"],
    }
    for t in teams_resp
])
teams_df.to_csv(f"{DATA_DIR}/teams.csv", index=False)
print(f"teams: {teams_df.shape[0]} rows")

# ============================================================
# Standings (for display)
# ============================================================
standings = pb.standings(SEASON)
standings_rows = []
for div_df in standings:
    for _, row in div_df.iterrows():
        standings_rows.append({
            "team_name": row["Tm"],
            "wins": int(row["W"]),
            "losses": int(row["L"]),
            "win_pct": float(row["W-L%"]),
            "games_back": row["GB"],
        })
standings_df = pd.DataFrame(standings_rows)
standings_df.to_csv(f"{DATA_DIR}/standings_raw.csv", index=False)
print(f"standings: {standings_df.shape[0]} rows")

# ============================================================
# Team-level runs scored / runs allowed (Pythagorean inputs)
# ============================================================
team_runs_rows = []
for _, t in teams_df.iterrows():
    tid = t["team_id"]
    hit = requests.get(
        f"https://statsapi.mlb.com/api/v1/teams/{tid}/stats",
        params={"stats": "season", "group": "hitting", "season": SEASON},
    ).json()
    pitch = requests.get(
        f"https://statsapi.mlb.com/api/v1/teams/{tid}/stats",
        params={"stats": "season", "group": "pitching", "season": SEASON},
    ).json()
    try:
        runs_scored = hit["stats"][0]["splits"][0]["stat"]["runs"]
        games_played = hit["stats"][0]["splits"][0]["stat"]["gamesPlayed"]
    except (KeyError, IndexError):
        runs_scored, games_played = None, None
    try:
        runs_allowed = pitch["stats"][0]["splits"][0]["stat"]["runs"]
    except (KeyError, IndexError):
        runs_allowed = None
    team_runs_rows.append({
        "team_id": tid,
        "team_name": t["name"],
        "abbreviation": t["abbreviation"],
        "division": t["division"],
        "league": t["league"],
        "games_played": games_played,
        "runs_scored": runs_scored,
        "runs_allowed": runs_allowed,
    })
    time.sleep(0.05)

team_runs_df = pd.DataFrame(team_runs_rows)
team_runs_df.to_csv(f"{DATA_DIR}/team_runs.csv", index=False)
print(f"team_runs: {team_runs_df.shape[0]} rows")

# ============================================================
# Full league schedule (played + remaining)
# ============================================================
sched_resp = requests.get(
    "https://statsapi.mlb.com/api/v1/schedule",
    params={"sportId": 1, "season": SEASON, "gameType": "R"},
).json()

game_rows = []
for d in sched_resp["dates"]:
    for g in d["games"]:
        home = g["teams"]["home"]
        away = g["teams"]["away"]
        game_rows.append({
            "game_pk": g["gamePk"],
            "date": g["officialDate"],
            "status": g["status"]["detailedState"],
            "home_team_id": home["team"]["id"],
            "home_team_name": home["team"]["name"],
            "away_team_id": away["team"]["id"],
            "away_team_name": away["team"]["name"],
            "home_score": home.get("score"),
            "away_score": away.get("score"),
        })
schedule_df = pd.DataFrame(game_rows)
schedule_df.to_csv(f"{DATA_DIR}/schedule.csv", index=False)
print(f"schedule: {schedule_df.shape[0]} rows, statuses: {schedule_df['status'].value_counts().to_dict()}")

# ============================================================
# Cubs active roster
# ============================================================
roster_resp = requests.get(
    f"https://statsapi.mlb.com/api/v1/teams/{CUBS_TEAM_ID}/roster",
    params={"rosterType": "active"},
).json()["roster"]
roster_df = pd.DataFrame([
    {
        "mlb_id": p["person"]["id"],
        "name": p["person"]["fullName"],
        "position": p["position"]["abbreviation"],
    }
    for p in roster_resp
])
roster_df.to_csv(f"{DATA_DIR}/cubs_roster.csv", index=False)
print(f"cubs roster: {roster_df.shape[0]} players")

cubs_ids = set(roster_df["mlb_id"])

# ============================================================
# Hitter stats: Baseball-Reference slash line + bWAR
# ============================================================
bat_bref = pb.batting_stats_bref(SEASON)
bat_bref["mlbID"] = pd.to_numeric(bat_bref["mlbID"], errors="coerce")
cubs_bat = bat_bref[bat_bref["mlbID"].isin(cubs_ids)].copy()
cubs_bat.to_csv(f"{DATA_DIR}/cubs_batting_bref.csv", index=False)
print(f"cubs batting (bref): {cubs_bat.shape[0]} rows")

war_bat = pb.bwar_bat(return_all=False)
war_bat_2026 = war_bat[(war_bat["year_ID"] == SEASON) & (war_bat["mlb_ID"].isin(cubs_ids))].copy()
war_bat_2026.to_csv(f"{DATA_DIR}/cubs_batting_war.csv", index=False)
print(f"cubs batting WAR: {war_bat_2026.shape[0]} rows")

# League-wide average OBP/SLG for OPS+ calculation (qualified hitters only, sanity filter on PA)
league_avg_bat = bat_bref[bat_bref["PA"] >= 50]
league_obp = league_avg_bat["OBP"].mean()
league_slg = league_avg_bat["SLG"].mean()
pd.DataFrame([{"league_obp": league_obp, "league_slg": league_slg}]).to_csv(
    f"{DATA_DIR}/league_avg_batting.csv", index=False
)
print(f"league avg OBP={league_obp:.3f} SLG={league_slg:.3f}")

# ============================================================
# Pitcher stats: Baseball-Reference stats + bWAR (has ERA+)
# ============================================================
pitch_bref = pb.pitching_stats_bref(SEASON)
pitch_bref["mlbID"] = pd.to_numeric(pitch_bref["mlbID"], errors="coerce")
cubs_pitch = pitch_bref[pitch_bref["mlbID"].isin(cubs_ids)].copy()
cubs_pitch.to_csv(f"{DATA_DIR}/cubs_pitching_bref.csv", index=False)
print(f"cubs pitching (bref): {cubs_pitch.shape[0]} rows")

war_pitch = pb.bwar_pitch(return_all=False)
war_pitch_2026 = war_pitch[(war_pitch["year_ID"] == SEASON) & (war_pitch["mlb_ID"].isin(cubs_ids))].copy()
war_pitch_2026.to_csv(f"{DATA_DIR}/cubs_pitching_war.csv", index=False)
print(f"cubs pitching WAR: {war_pitch_2026.shape[0]} rows")

# ============================================================
# Metadata (pull timestamp, shown on the dashboard)
# ============================================================
pd.DataFrame([{"last_updated": date.today().strftime("%B %d, %Y")}]).to_csv(
    "../exports/metadata.csv", index=False
)

print("\nDone.")
