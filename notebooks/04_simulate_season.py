"""
Monte Carlo simulation of the rest of the 2026 MLB season + playoffs.

Team strength = blend of actual win% and Pythagorean win% (run-differential
based expectation), which smooths out small-sample noise while still
respecting real results. Each remaining game's win probability comes from
the log5 formula (standard sabermetric method for combining two teams'
win rates into a head-to-head probability), plus a fixed home-field edge.

The regular season is simulated first (vectorized across all simulations
at once for speed), then division winners / wild cards are determined,
then the full playoff bracket (Wild Card -> Division Series -> Championship
Series -> World Series) is simulated game-by-game per simulation run.
"""
import numpy as np
import pandas as pd

np.random.seed(42)

N_SIMS = 5000
HOME_FIELD_EDGE = 0.03  # flat bump to home team's win probability
CUBS_ID = 112

standings = pd.read_csv("../exports/team_standings.csv")
schedule = pd.read_csv("../data/schedule.csv")
teams = pd.read_csv("../data/teams.csv")

# ============================================================
# Team strength: blend actual win% and Pythagorean win%
# ============================================================
standings["strength"] = 0.5 * standings["win_pct"] + 0.5 * standings["pyth_win_pct"]
strength_by_id = dict(zip(standings["team_id"], standings["strength"]))
division_by_id = dict(zip(standings["team_id"], standings["division"]))
league_by_id = dict(zip(standings["team_id"], standings["league"]))
name_by_id = dict(zip(standings["team_id"], standings["team_name"]))
abbr_by_id = dict(zip(standings["team_id"], standings["abbreviation"]))
wins_by_id = dict(zip(standings["team_id"], standings["wins"]))
team_ids = sorted(standings["team_id"].tolist())
id_to_idx = {tid: i for i, tid in enumerate(team_ids)}
n_teams = len(team_ids)


def log5(p_a, p_b):
    denom = p_a + p_b - 2 * p_a * p_b
    if denom <= 0:
        return 0.5
    return (p_a - p_a * p_b) / denom


def game_win_prob(home_id, away_id):
    p = log5(strength_by_id[home_id], strength_by_id[away_id])
    return float(np.clip(p + HOME_FIELD_EDGE, 0.02, 0.98))


# ============================================================
# Regular season: vectorized simulation of all remaining games
# ============================================================
remaining = schedule[~schedule["status"].isin(["Final", "Completed Early"])].copy()
remaining = remaining.dropna(subset=["home_team_id", "away_team_id"])
remaining["home_team_id"] = remaining["home_team_id"].astype(int)
remaining["away_team_id"] = remaining["away_team_id"].astype(int)

home_idx = remaining["home_team_id"].map(id_to_idx).to_numpy()
away_idx = remaining["away_team_id"].map(id_to_idx).to_numpy()
win_probs = np.array([
    game_win_prob(h, a) for h, a in zip(remaining["home_team_id"], remaining["away_team_id"])
])
n_games = len(remaining)
print(f"Simulating {n_games} remaining games x {N_SIMS} iterations...")

base_wins = np.array([wins_by_id[tid] for tid in team_ids])

random_matrix = np.random.random((N_SIMS, n_games))
home_wins_bool = random_matrix < win_probs[None, :]

final_wins_matrix = np.tile(base_wins, (N_SIMS, 1)).astype(float)
for sim_i in range(N_SIMS):
    hw = home_wins_bool[sim_i]
    np.add.at(final_wins_matrix[sim_i], home_idx[hw], 1)
    np.add.at(final_wins_matrix[sim_i], away_idx[~hw], 1)

print("Regular season simulation done.")

# ============================================================
# Playoff simulation (per-sim, follows real MLB bracket format)
# ============================================================
divisions = standings.groupby("division")["team_id"].apply(list).to_dict()
leagues = standings["league"].unique().tolist()
league_divisions = {
    lg: [d for d in divisions if standings[standings["division"] == d]["league"].iloc[0] == lg]
    for lg in leagues
}


def home_pattern(best_of):
    """Real MLB hosting format: WC = higher seed hosts all games;
    DS = 2-2-1; CS/WS = 2-3-2. Returns True/False per game index for
    whether the series' 'a' team hosts that game."""
    if best_of == 3:
        return [True, True, True]
    if best_of == 5:
        return [True, True, False, False, True]
    return [True, True, False, False, False, True, True]  # best_of == 7


def simulate_series(team_a, team_b, best_of, a_hosts_first):
    """a_hosts_first: True if team_a has home-field advantage in the series."""
    wins_needed = best_of // 2 + 1
    a_wins, b_wins = 0, 0
    game_num = 0
    pattern = home_pattern(best_of)
    while a_wins < wins_needed and b_wins < wins_needed:
        a_is_home = pattern[game_num] if a_hosts_first else not pattern[game_num]
        home, away = (team_a, team_b) if a_is_home else (team_b, team_a)
        p_home = game_win_prob(home, away)
        if np.random.random() < p_home:
            winner = home
        else:
            winner = away
        if winner == team_a:
            a_wins += 1
        else:
            b_wins += 1
        game_num += 1
    return team_a if a_wins > b_wins else team_b


def get_league_playoff_teams(league_wins, league):
    """Return (seed1..seed6) team_ids for a league given a wins-by-id dict."""
    div_winners = []
    for div in league_divisions[league]:
        div_teams = divisions[div]
        best = max(div_teams, key=lambda t: league_wins[t])
        div_winners.append(best)
    div_winners.sort(key=lambda t: league_wins[t], reverse=True)

    all_league_teams = [t for d in league_divisions[league] for t in divisions[d]]
    non_winners = [t for t in all_league_teams if t not in div_winners]
    non_winners.sort(key=lambda t: league_wins[t], reverse=True)
    wild_cards = non_winners[:3]

    return div_winners + wild_cards  # seeds 1-6


results = {
    "division_winner": {tid: 0 for tid in team_ids},
    "playoffs": {tid: 0 for tid in team_ids},
    "league_champ": {tid: 0 for tid in team_ids},
    "world_series_champ": {tid: 0 for tid in team_ids},
}

for sim_i in range(N_SIMS):
    league_wins = {tid: final_wins_matrix[sim_i, id_to_idx[tid]] for tid in team_ids}

    league_champs = {}
    for league in leagues:
        seeds = get_league_playoff_teams(league_wins, league)
        for t in seeds[:3]:
            results["division_winner"][t] += 1
        for t in seeds:
            results["playoffs"][t] += 1

        # Wild Card round: seed3 vs seed6, seed4 vs seed5 (best of 3, higher seed hosts all)
        wc1_winner = simulate_series(seeds[2], seeds[5], 3, a_hosts_first=True)
        wc2_winner = simulate_series(seeds[3], seeds[4], 3, a_hosts_first=True)

        # Division Series: seed1 vs lower remaining seed, seed2 vs the other
        wc_winners = sorted([wc1_winner, wc2_winner], key=lambda t: seeds.index(t))
        ds1_winner = simulate_series(seeds[0], wc_winners[-1], 5, a_hosts_first=True)
        ds2_winner = simulate_series(seeds[1], wc_winners[0], 5, a_hosts_first=True)

        # Championship Series
        higher = ds1_winner if seeds.index(ds1_winner) < seeds.index(ds2_winner) else ds2_winner
        lower = ds2_winner if higher == ds1_winner else ds1_winner
        champ = simulate_series(higher, lower, 7, a_hosts_first=True)
        league_champs[league] = champ
        results["league_champ"][champ] += 1

    al_champ = league_champs.get("American League")
    nl_champ = league_champs.get("National League")
    if al_champ and nl_champ:
        ws_winner = simulate_series(nl_champ, al_champ, 7, a_hosts_first=True)
        results["world_series_champ"][ws_winner] += 1

print("Playoff simulation done.")

# ============================================================
# Export results
# ============================================================
rows = []
for tid in team_ids:
    rows.append({
        "team_id": tid,
        "team_name": name_by_id[tid],
        "abbreviation": abbr_by_id[tid],
        "division": division_by_id[tid],
        "league": league_by_id[tid],
        "current_wins": wins_by_id[tid],
        "strength": round(strength_by_id[tid], 4),
        "avg_projected_wins": round(float(final_wins_matrix[:, id_to_idx[tid]].mean()), 1),
        "division_win_pct": round(results["division_winner"][tid] / N_SIMS, 4),
        "playoff_pct": round(results["playoffs"][tid] / N_SIMS, 4),
        "league_champ_pct": round(results["league_champ"][tid] / N_SIMS, 4),
        "world_series_pct": round(results["world_series_champ"][tid] / N_SIMS, 4),
    })

odds_df = pd.DataFrame(rows).sort_values("world_series_pct", ascending=False)
odds_df.to_csv("../exports/season_odds.csv", index=False)

print("\n=== NL Central odds ===")
print(odds_df[odds_df["division"] == "National League Central"][
    ["team_name", "current_wins", "avg_projected_wins", "division_win_pct", "playoff_pct", "world_series_pct"]
].to_string(index=False))

cubs_row = odds_df[odds_df["team_id"] == CUBS_ID].iloc[0]
print(f"\nCubs: {cubs_row['division_win_pct']:.1%} to win NL Central, "
      f"{cubs_row['playoff_pct']:.1%} to make playoffs, "
      f"{cubs_row['world_series_pct']:.1%} to win World Series")

# ============================================================
# Cubs' next 10 games with per-game win probability
# ============================================================
from datetime import date as _date

today_str = _date.today().isoformat()
cubs_upcoming = remaining[
    ((remaining["home_team_id"] == CUBS_ID) | (remaining["away_team_id"] == CUBS_ID))
    & (remaining["date"] >= today_str)
].sort_values("date").head(10).copy()

upcoming_rows = []
for _, g in cubs_upcoming.iterrows():
    is_home = g["home_team_id"] == CUBS_ID
    opponent_id = g["away_team_id"] if is_home else g["home_team_id"]
    p_cubs_win = game_win_prob(CUBS_ID, opponent_id) if is_home else 1 - game_win_prob(opponent_id, CUBS_ID)
    upcoming_rows.append({
        "date": g["date"],
        "opponent": name_by_id.get(opponent_id, "Unknown"),
        "home_away": "Home" if is_home else "Away",
        "cubs_win_probability": round(p_cubs_win, 4),
    })

upcoming_df = pd.DataFrame(upcoming_rows)
upcoming_df.to_csv("../exports/cubs_upcoming_games.csv", index=False)
print(f"\n=== Cubs next {len(upcoming_df)} games ===")
print(upcoming_df.to_string(index=False))

# ============================================================
# Cubs' last 10 games (actual results, for recent-form context)
# ============================================================
cubs_played = schedule[
    ((schedule["home_team_id"] == CUBS_ID) | (schedule["away_team_id"] == CUBS_ID))
    & (schedule["status"].isin(["Final", "Completed Early"]))
].sort_values("date").tail(10).copy()

recent_rows = []
for _, g in cubs_played.iterrows():
    is_home = g["home_team_id"] == CUBS_ID
    opponent_id = g["away_team_id"] if is_home else g["home_team_id"]
    cubs_score = g["home_score"] if is_home else g["away_score"]
    opp_score = g["away_score"] if is_home else g["home_score"]
    result = "W" if cubs_score > opp_score else ("L" if cubs_score < opp_score else "T")
    recent_rows.append({
        "date": g["date"],
        "opponent": name_by_id.get(opponent_id, "Unknown"),
        "home_away": "Home" if is_home else "Away",
        "result": result,
        "score": f"{int(cubs_score)}-{int(opp_score)}",
    })

recent_df = pd.DataFrame(recent_rows)
recent_df.to_csv("../exports/cubs_last_10_games.csv", index=False)
print(f"\n=== Cubs last {len(recent_df)} games ===")
print(recent_df.to_string(index=False))

print("\nDone.")
