"""
Pull Cubs fielding stats (not available from the earlier batting/
pitching pulls) and build a small "Best Of" table for three KPI
cards: Best Batter (by WAR, showing AVG), Best Pitcher (by WAR,
showing ERA), Best Fielder (by fielding %, min innings threshold).
"""
import time
import requests
import pandas as pd

SEASON = 2026
MIN_FIELDING_INNINGS = 400  # ~half a season as a primary defender, filters out small-sample "perfect" streaks

roster = pd.read_csv("../data/cubs_roster.csv")

# ============================================================
# Pull per-player fielding stats from the MLB Stats API
# ============================================================
fielding_rows = []
for _, p in roster.iterrows():
    r = requests.get(
        f"https://statsapi.mlb.com/api/v1/people/{p['mlb_id']}/stats",
        params={"stats": "season", "group": "fielding", "season": SEASON},
    ).json()
    try:
        splits = r["stats"][0]["splits"]
    except (KeyError, IndexError):
        continue
    # A player can have multiple splits (played multiple positions) --
    # take the one with the most innings.
    best_split = max(splits, key=lambda s: float(s["stat"].get("innings", 0) or 0))
    stat = best_split["stat"]
    fielding_rows.append({
        "mlb_id": p["mlb_id"],
        "name": p["name"],
        "position": stat.get("position", {}).get("abbreviation", p["position"]),
        "innings": float(stat.get("innings", 0) or 0),
        "fielding_pct": float(stat.get("fielding", 0) or 0),
        "errors": stat.get("errors", 0),
    })
    time.sleep(0.05)

fielding_df = pd.DataFrame(fielding_rows)
fielding_df.to_csv("../data/cubs_fielding.csv", index=False)
print(f"cubs fielding: {fielding_df.shape[0]} players")
print(fielding_df.sort_values("fielding_pct", ascending=False).to_string(index=False))

# ============================================================
# Best Batter (by WAR, min PA so it's a real sample) -- show AVG
# ============================================================
hitters = pd.read_csv("../exports/cubs_hitters.csv")
qualified_hitters = hitters[hitters["PA"] >= 100]
best_batter = qualified_hitters.sort_values("WAR", ascending=False).iloc[0]

# ============================================================
# Best Pitcher (by WAR, min IP) -- show ERA
# ============================================================
pitchers = pd.read_csv("../exports/cubs_pitchers.csv")
qualified_pitchers = pitchers[pitchers["IP"] >= 20]
best_pitcher = qualified_pitchers.sort_values("WAR", ascending=False).iloc[0]

# ============================================================
# Best Fielder (by fielding %, min innings, position players only --
# pitchers' fielding stats are a trivial/different thing, and a low
# innings bar lets small-sample zero-error streaks look misleadingly
# perfect, crowding out real everyday defenders)
# ============================================================
qualified_fielders = fielding_df[
    (fielding_df["innings"] >= MIN_FIELDING_INNINGS) & (fielding_df["position"] != "P")
]
best_fielder = qualified_fielders.sort_values("fielding_pct", ascending=False).iloc[0]

best_of = pd.DataFrame([
    {
        "category": "Best Batter",
        "player": best_batter["player"],
        "stat_value": f"{best_batter['AVG']:.3f} AVG",
        "display_text": f"{best_batter['player']} — {best_batter['AVG']:.3f} AVG",
    },
    {
        "category": "Best Pitcher",
        "player": best_pitcher["player"],
        "stat_value": f"{best_pitcher['ERA']:.2f} ERA",
        "display_text": f"{best_pitcher['player']} — {best_pitcher['ERA']:.2f} ERA",
    },
    {
        "category": "Best Fielder",
        "player": best_fielder["name"],
        "stat_value": f"{best_fielder['fielding_pct']:.3f} FLD%",
        "display_text": f"{best_fielder['name']} — {best_fielder['fielding_pct']:.3f} FLD%",
    },
])
best_of.to_csv("../exports/cubs_best_of.csv", index=False)
print("\n=== Best Of ===")
print(best_of.to_string(index=False))

print("\nDone.")
