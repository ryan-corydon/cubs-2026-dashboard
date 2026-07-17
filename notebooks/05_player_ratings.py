"""
Build clean hitter and pitcher rating tables for the Cubs roster:
- Hitters: AVG/OBP/SLG/OPS, HR, RBI, bWAR, and OPS+ (computed from
  league-average OBP/SLG — the standard sabermetric ratio formula,
  not park-factor adjusted).
- Pitchers: ERA, WHIP, bWAR, ERA+ (from Baseball-Reference), and FIP
  (computed via the standard formula with a fixed league constant).
"""
import pandas as pd

FIP_CONSTANT = 3.10  # standard current-era approximation

roster = pd.read_csv("../data/cubs_roster.csv")

league_avg = pd.read_csv("../data/league_avg_batting.csv").iloc[0]
league_obp, league_slg = league_avg["league_obp"], league_avg["league_slg"]

# ============================================================
# Hitters
# ============================================================
bat = pd.read_csv("../data/cubs_batting_bref.csv")
war_bat = pd.read_csv("../data/cubs_batting_war.csv")

war_bat_agg = war_bat.groupby("mlb_ID", as_index=False).agg(WAR=("WAR", "sum"))

hitters = bat.merge(war_bat_agg, left_on="mlbID", right_on="mlb_ID", how="left")
hitters = hitters.merge(roster[["mlb_id", "name", "position"]], left_on="mlbID", right_on="mlb_id", how="left")
hitters["display_name"] = hitters["name"].fillna(hitters["Name"])
hitters["WAR"] = hitters["WAR"].fillna(0)
hitters["OPS_plus"] = (100 * (hitters["OBP"] / league_obp + hitters["SLG"] / league_slg - 1)).round(0)

hitters_out = hitters[[
    "display_name", "position", "G", "PA", "HR", "RBI", "BA", "OBP", "SLG", "OPS", "OPS_plus", "WAR"
]].rename(columns={"display_name": "player", "BA": "AVG"})
hitters_out = hitters_out.sort_values("WAR", ascending=False)
hitters_out.to_csv("../exports/cubs_hitters.csv", index=False)
print("=== Hitters ===")
print(hitters_out.to_string(index=False))

# ============================================================
# Pitchers
# ============================================================
pitch = pd.read_csv("../data/cubs_pitching_bref.csv")
war_pitch = pd.read_csv("../data/cubs_pitching_war.csv")

# Some pitchers have multiple stint rows (mid-season role/team changes)
# -- sum WAR, weight ERA+ by games as a reasonable single-number summary.
def weighted_era_plus(group):
    if group["G"].sum() == 0:
        return group["ERA_plus"].mean()
    return (group["ERA_plus"] * group["G"]).sum() / group["G"].sum()

war_pitch_agg = war_pitch.groupby("mlb_ID").apply(
    lambda g: pd.Series({"WAR": g["WAR"].sum(), "ERA_plus": weighted_era_plus(g)}),
    include_groups=False,
).reset_index()

pitchers = pitch.merge(war_pitch_agg, left_on="mlbID", right_on="mlb_ID", how="left")
pitchers = pitchers.merge(roster[["mlb_id", "name", "position"]], left_on="mlbID", right_on="mlb_id", how="left")
pitchers["display_name"] = pitchers["name"].fillna(pitchers["Name"])
pitchers["WAR"] = pitchers["WAR"].fillna(0)
pitchers["FIP"] = (
    (13 * pitchers["HR"] + 3 * (pitchers["BB"] + pitchers["HBP"]) - 2 * pitchers["SO"]) / pitchers["IP"]
    + FIP_CONSTANT
).round(2)

pitchers_out = pitchers[[
    "display_name", "G", "GS", "W", "L", "SV", "IP", "ERA", "WHIP", "FIP", "ERA_plus", "SO", "WAR"
]].rename(columns={"display_name": "player", "ERA_plus": "ERA_plus_"})
pitchers_out = pitchers_out.rename(columns={"ERA_plus_": "ERA+"})
pitchers_out["ERA+"] = pitchers_out["ERA+"].round(0)
pitchers_out = pitchers_out.sort_values("WAR", ascending=False)
pitchers_out.to_csv("../exports/cubs_pitchers.csv", index=False)
print("\n=== Pitchers ===")
print(pitchers_out.to_string(index=False))

print("\nDone.")
