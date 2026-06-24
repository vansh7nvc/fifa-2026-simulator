import json
import pickle
import pandas as pd
import numpy as np

# Load ML components
with open('models/model.pkl', 'rb') as f:
    data = pickle.load(f)
model_outcome = data['model_outcome']
model_xg_home = data['model_xg_home']
model_xg_away = data['model_xg_away']

df_team_stats = pd.read_csv('data/team_features_final.csv').set_index('team')
df_train = pd.read_csv('data/training_features.csv')

def get_latest_stats(team):
    team_matches = df_train[(df_train['home_team'] == team) | (df_train['away_team'] == team)].sort_values(by='date', ascending=False)
    form = gs = gc = 0
    if len(team_matches) > 0:
        latest = team_matches.iloc[0]
        if latest['home_team'] == team:
            form, gs, gc = latest['home_form'], latest['home_gs_avg'], latest['home_gc_avg']
        else:
            form, gs, gc = latest['away_form'], latest['away_gs_avg'], latest['away_gc_avg']
    elo = df_team_stats.loc[team]['elo_rating'] if team in df_team_stats.index else 1500.0
    sb_xg = df_team_stats.loc[team]['sb_xg_per_game'] if team in df_team_stats.index else 1.0
    return {'form': form, 'gs_avg': gs, 'gc_avg': gc, 'elo_rating': elo, 'sb_xg_per_game': sb_xg}

latest_stats = {team: get_latest_stats(team) for team in df_team_stats.index}

# Read Standings from Excel
df_standings_excel = pd.read_excel('FIFA_World_Cup_2026_Group_Standings.xlsx')

def fix_name(name):
    if 'rkiye' in name: return 'Turkey'
    if 'Ivoire' in name: return 'Ivory Coast'
    if 'Cura' in name: return 'Curaçao'
    if 'Czechia' in name: return 'Czech Republic'
    if 'Cabo Verde' in name: return 'Cape Verde'
    if name == 'USA': return 'United States'
    return name

groups = {}
for _, row in df_standings_excel.iterrows():
    g = row['Group']
    t = fix_name(row['Team'])
    if g not in groups:
        groups[g] = {}
    groups[g][t] = {'pts': row['Pts'], 'gf': row['GF'], 'ga': row['GA']}

def simulate_hybrid_match(team_a, team_b, a_stats, b_stats, allow_draw=True):
    input_data = pd.DataFrame([{
        'home_form': a_stats['form'], 'home_gs_avg': a_stats['gs_avg'], 'home_gc_avg': a_stats['gc_avg'],
        'away_form': b_stats['form'], 'away_gs_avg': b_stats['gs_avg'], 'away_gc_avg': b_stats['gc_avg'],
        'home_elo': a_stats['elo_rating'], 'away_elo': b_stats['elo_rating'],
        'elo_diff': a_stats['elo_rating'] - b_stats['elo_rating'],
        'home_sb_xg': a_stats['sb_xg_per_game'], 'away_sb_xg': b_stats['sb_xg_per_game'],
        'neutral': 1
    }])
    
    prob = model_outcome.predict_proba(input_data)[0]
    xg_home = max(0, model_xg_home.predict(input_data)[0])
    xg_away = max(0, model_xg_away.predict(input_data)[0])
    
    # HYBRID THRESHOLD LOGIC
    max_prob = max(prob)
    max_idx = int(np.argmax(prob))
    
    if max_prob > 0.65:
        # High confidence -> deterministic
        outcome = max_idx
    else:
        # Close match -> stochastic
        outcome = int(np.random.choice([0, 1, 2], p=prob))
        
    if not allow_draw and outcome == 1:
        # If it's a knockout stage, deterministic penalty shootout favors the higher prob team
        outcome = 2 if prob[2] > prob[0] else 0

    if outcome == 2:
        a_goals = max(1, int(np.random.poisson(xg_home)))
        b_goals = max(0, int(np.random.poisson(xg_away)))
        if a_goals <= b_goals: a_goals = b_goals + 1
    elif outcome == 0:
        a_goals = max(0, int(np.random.poisson(xg_home)))
        b_goals = max(1, int(np.random.poisson(xg_away)))
        if b_goals <= a_goals: b_goals = a_goals + 1
    else:
        goals = int(np.random.poisson((xg_home + xg_away) / 2))
        a_goals = b_goals = goals

    return {"winner": team_a if outcome == 2 else (team_b if outcome == 0 else "Draw"), "a_goals": int(a_goals), "b_goals": int(b_goals), "outcome": int(outcome)}

print("Simulating Matchday 3...")
for group_name, teams_data in groups.items():
    # Sort teams by points, pair 1v2 and 3v4 for Matchday 3 drama
    sorted_teams = sorted(teams_data.keys(), key=lambda x: teams_data[x]['pts'], reverse=True)
    matchups = [(sorted_teams[0], sorted_teams[1]), (sorted_teams[2], sorted_teams[3])]
    
    for t1, t2 in matchups:
        res = simulate_hybrid_match(t1, t2, latest_stats[t1], latest_stats[t2], allow_draw=True)
        teams_data[t1]['gf'] += res['a_goals']
        teams_data[t1]['ga'] += res['b_goals']
        teams_data[t2]['gf'] += res['b_goals']
        teams_data[t2]['ga'] += res['a_goals']
        
        if res['outcome'] == 2:
            teams_data[t1]['pts'] += 3
        elif res['outcome'] == 0:
            teams_data[t2]['pts'] += 3
        else:
            teams_data[t1]['pts'] += 1
            teams_data[t2]['pts'] += 1

print("Advancing to Knockouts...")
standings_flat = []
for group_name, teams_data in groups.items():
    for team, stats in teams_data.items():
        stats['gd'] = stats['gf'] - stats['ga']
        stats['team'] = team
        stats['group'] = group_name
        standings_flat.append(stats)

df_standings = pd.DataFrame(standings_flat).sort_values(by=['group', 'pts', 'gd', 'gf'], ascending=[True, False, False, False])
advanced = []
thirds = []

for g in df_standings['group'].unique():
    group_teams = df_standings[df_standings['group'] == g]
    advanced.append(group_teams.iloc[0]['team'])
    advanced.append(group_teams.iloc[1]['team'])
    thirds.append(group_teams.iloc[2])

df_thirds = pd.DataFrame(thirds).sort_values(by=['pts', 'gd', 'gf'], ascending=[False, False, False])
advanced.extend(df_thirds.head(8)['team'].tolist())

print(f"32 Teams Advanced: {len(advanced)}")

bracket = []
current_round = advanced
round_names = {32: "Round of 32", 16: "Round of 16", 8: "Quarter Finals", 4: "Semi Finals", 2: "Final"}

while len(current_round) > 1:
    next_round = []
    round_matches = []
    for i in range(0, len(current_round), 2):
        t1 = current_round[i]
        t2 = current_round[i+1]
        res = simulate_hybrid_match(t1, t2, latest_stats[t1], latest_stats[t2], allow_draw=False)
        next_round.append(res['winner'])
        round_matches.append({"t1": t1, "t2": t2, "res": res})
        
    bracket.append({"round": round_names[len(current_round)], "matches": round_matches})
    current_round = next_round

print(f"Tournament Winner: {current_round[0]}")

output_data = {
    'group_standings': df_standings.to_dict('records'),
    'knockout_bracket': bracket,
    'winner': current_round[0]
}

with open('data/hybrid_bracket.json', 'w') as f:
    json.dump(output_data, f, indent=4)
print("Saved final deterministic hybrid prediction to data/hybrid_bracket.json")
