import pandas as pd
import numpy as np
import random
import urllib.request

def create_groups(teams):
    url = "https://raw.githubusercontent.com/openfootball/worldcup/master/2026--usa/cup.txt"
    try:
        data = urllib.request.urlopen(url).read().decode('utf-8', errors='replace')
        groups = {}
        for line in data.split('\n'):
            if 'Group ' in line and '|' in line:
                part1, part2 = line.split('|')
                group_name = part1.replace('Group', '').strip()
                group_teams = [t.strip() for t in part2.split('  ') if t.strip()]
                
                groups[group_name] = []
                for gt in group_teams:
                    if gt == 'USA': gt = 'United States'
                    elif gt == 'Bosnia & Herzegovina': gt = 'Bosnia and Herzegovina'
                    elif 'Cura' in gt: gt = 'Curaçao'
                    
                    if gt in teams:
                        groups[group_name].append(gt)
                    else:
                        print(f"Warning: {gt} not found in valid teams list.")
        
        # Verify we got 12 groups of 4
        if len(groups) == 12 and all(len(g) == 4 for g in groups.values()):
            return groups
        print("Failed to map all 48 teams properly. Falling back to random groups.")
    except Exception as e:
        print(f"Failed to fetch real groups: {e}")
        
    # simple randomized grouping fallback
    shuffled = teams.copy()
    random.shuffle(shuffled)
    groups = {}
    for i in range(12):
        group_name = chr(65 + i) # A, B, C... L
        groups[group_name] = shuffled[i*4:(i+1)*4]
    return groups

def get_match_prediction(model_outcome, model_xg_home, model_xg_away, team_a, team_b, a_stats, b_stats):
    """Uses the ML model to predict a match between team A and team B"""
    input_data = pd.DataFrame([{
        'home_form': a_stats['form'], 'home_gs_avg': a_stats['gs_avg'], 'home_gc_avg': a_stats['gc_avg'],
        'away_form': b_stats['form'], 'away_gs_avg': b_stats['gs_avg'], 'away_gc_avg': b_stats['gc_avg'],
        'home_elo': a_stats['elo_rating'],
        'away_elo': b_stats['elo_rating'],
        'elo_diff': a_stats['elo_rating'] - b_stats['elo_rating'],
        'home_sb_xg': a_stats['sb_xg_per_game'],
        'away_sb_xg': b_stats['sb_xg_per_game'],
        'neutral': 1
    }])
    
    prob = model_outcome.predict_proba(input_data)[0]
    xg_home = max(0, model_xg_home.predict(input_data)[0])
    xg_away = max(0, model_xg_away.predict(input_data)[0])
    
    # We simulate actual goals using Poisson distribution around xG
    # But since it's a direct prediction, we can just use the most likely outcome
    # For knockouts, we need a winner if it's a draw.
    
    # Let's do a stochastic simulation based on probabilities
    outcome = np.random.choice([0, 1, 2], p=prob)
    
    # Assign goals based on outcome and xG
    if outcome == 2: # Home win
        a_goals = max(1, int(np.random.poisson(xg_home)))
        b_goals = max(0, int(np.random.poisson(xg_away)))
        if a_goals <= b_goals: a_goals = b_goals + 1
    elif outcome == 0: # Away win
        a_goals = max(0, int(np.random.poisson(xg_home)))
        b_goals = max(1, int(np.random.poisson(xg_away)))
        if b_goals <= a_goals: b_goals = a_goals + 1
    else: # Draw
        goals = int(np.random.poisson((xg_home + xg_away) / 2))
        a_goals = goals
        b_goals = goals

    return {
        "winner": team_a if outcome == 2 else (team_b if outcome == 0 else "Draw"),
        "a_goals": a_goals,
        "b_goals": b_goals,
        "prob": prob,
        "outcome": outcome
    }

def simulate_group_stage(groups, model_outcome, model_xg_home, model_xg_away, latest_stats):
    standings = []
    matches = []
    
    for group_name, teams in groups.items():
        group_table = {t: {"pts": 0, "gf": 0, "ga": 0, "gd": 0, "group": group_name} for t in teams}
        
        # Round Robin
        for i in range(len(teams)):
            for j in range(i+1, len(teams)):
                t1, t2 = teams[i], teams[j]
                res = get_match_prediction(model_outcome, model_xg_home, model_xg_away, t1, t2, latest_stats[t1], latest_stats[t2])
                
                group_table[t1]['gf'] += res['a_goals']
                group_table[t1]['ga'] += res['b_goals']
                group_table[t2]['gf'] += res['b_goals']
                group_table[t2]['ga'] += res['a_goals']
                
                if res['outcome'] == 2:
                    group_table[t1]['pts'] += 3
                elif res['outcome'] == 0:
                    group_table[t2]['pts'] += 3
                else:
                    group_table[t1]['pts'] += 1
                    group_table[t2]['pts'] += 1
                    
                matches.append({"t1": t1, "t2": t2, "res": res, "stage": f"Group {group_name}"})
                
        for t in teams:
            group_table[t]['gd'] = group_table[t]['gf'] - group_table[t]['ga']
            standings.append({"team": t, **group_table[t]})
            
    df_standings = pd.DataFrame(standings)
    return df_standings, matches

def advance_to_knockouts(df_standings):
    df_standings = df_standings.sort_values(by=['group', 'pts', 'gd', 'gf'], ascending=[True, False, False, False])
    
    advanced = []
    thirds = []
    
    # Top 2 from each group
    for g in df_standings['group'].unique():
        group_teams = df_standings[df_standings['group'] == g]
        advanced.append(group_teams.iloc[0]['team'])
        advanced.append(group_teams.iloc[1]['team'])
        thirds.append(group_teams.iloc[2])
        
    # Top 8 3rd placed teams
    df_thirds = pd.DataFrame(thirds).sort_values(by=['pts', 'gd', 'gf'], ascending=[False, False, False])
    best_thirds = df_thirds.head(8)['team'].tolist()
    
    advanced.extend(best_thirds)
    return advanced

def simulate_knockout(teams, model_outcome, model_xg_home, model_xg_away, latest_stats):
    bracket = []
    current_round = teams
    round_names = {32: "Round of 32", 16: "Round of 16", 8: "Quarter Finals", 4: "Semi Finals", 2: "Final"}
    
    while len(current_round) > 1:
        next_round = []
        round_matches = []
        for i in range(0, len(current_round), 2):
            t1 = current_round[i]
            t2 = current_round[i+1]
            res = get_match_prediction(model_outcome, model_xg_home, model_xg_away, t1, t2, latest_stats[t1], latest_stats[t2])
            
            # Penalties if draw
            if res['outcome'] == 1:
                winner = np.random.choice([t1, t2]) # 50/50 in penalties
                res['penalties'] = f"{winner} wins on penalties"
                res['winner'] = winner
            
            next_round.append(res['winner'])
            round_matches.append({"t1": t1, "t2": t2, "res": res})
            
        bracket.append({"round": round_names[len(current_round)], "matches": round_matches})
        current_round = next_round
        
    return bracket, current_round[0]
