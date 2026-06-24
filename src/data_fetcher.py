import pandas as pd
import numpy as np
import requests
import io
import os
import json
import random
import urllib.request
import re

# We will dynamically load the 48 teams from the 2026_squads.txt file.
TEAMS_2026 = []

def fetch_results():
    print("Fetching historical results...")
    url = "https://raw.githubusercontent.com/martj42/international_results/master/results.csv"
    df = pd.read_csv(url)
    df['date'] = pd.to_datetime(df['date'])
    return df

def fetch_2026_squads():
    url = 'https://raw.githubusercontent.com/openfootball/worldcup/master/more/2026_squads.txt'
    try:
        data = urllib.request.urlopen(url).read().decode('utf-8')
    except Exception as e:
        print(f"Error fetching openfootball data: {e}")
        return {}
    
    teams = {}
    current_team = None

    for line in data.split('\n'):
        line = line.strip()
        if line.startswith('== '):
            current_team = line[3:].split('#')[0].strip()
            teams[current_team] = []
        elif current_team and ',' in line and 'b.' in line:
            parts = line.split(',')
            if len(parts) >= 3:
                name_part = parts[1].strip()
                name_pos = name_part.rsplit(' ', 1)
                if len(name_pos) == 2:
                    name, pos = name_pos
                    name = name.strip()
                    pos = pos.strip()
                    # Fix position names to match our engine
                    if pos == 'FW': pos = 'FWD'
                    elif pos == 'DF': pos = 'DEF'
                    teams[current_team].append({'name': name, 'position': pos})
    return teams

def generate_real_players():
    global TEAMS_2026
    print("Fetching 2026 World Cup Squads from openfootball dataset...")
    np.random.seed(42)
    random.seed(42)
    
    squads = fetch_2026_squads()
    if not squads:
        print("Fallback to empty.")
        return
        
    TEAMS_2026 = list(squads.keys())
    
    team_bases = {}
    for i, team in enumerate(TEAMS_2026):
        if i < 10: base = np.random.randint(82, 89)
        elif i < 25: base = np.random.randint(76, 83)
        else: base = np.random.randint(70, 78)
        team_bases[team] = base

    players = []
    player_id = 1
    
    for team, squad in squads.items():
        base = team_bases[team]
        
        for p in squad:
            name = p['name']
            pos_group = p['position']
            
            superstar_boost = np.random.randint(4, 9) if random.random() > 0.9 else 0
            ovr = int(np.clip(np.random.normal(base, 3) + superstar_boost, 60, 94))
            
            if pos_group == "GK":
                att, dfn = int(ovr * 0.2), int(ovr * 1.1)
            elif pos_group == "DEF":
                att, dfn = int(ovr * 0.6), int(ovr * 1.1)
            elif pos_group == "MID":
                att, dfn = int(ovr * 1.0), int(ovr * 0.9)
            else:
                att, dfn = int(ovr * 1.15), int(ovr * 0.3)
                
            players.append({
                "player_id": player_id,
                "name": name,
                "team": team,
                "position": pos_group,
                "overall": min(ovr, 94),
                "attack": min(att, 96),
                "defense": min(dfn, 94),
                "goals_scored_tournament": 0
            })
            player_id += 1
                
    df_players = pd.DataFrame(players)
    df_players.to_csv('data/players.csv', index=False)
    
    team_stats = []
    for team in TEAMS_2026:
        team_p = df_players[df_players['team'] == team]
        top_11 = team_p.nlargest(11, 'overall')
        team_stats.append({
            "team": team,
            "squad_ovr": top_11['overall'].mean() if len(top_11) > 0 else 70,
            "squad_att": top_11['attack'].mean() if len(top_11) > 0 else 70,
            "squad_def": top_11['defense'].mean() if len(top_11) > 0 else 70
        })
    pd.DataFrame(team_stats).to_csv('data/team_stats.csv', index=False)
    print("Real players and team stats generated from openfootball.")

def calculate_form(df, date, team, n_matches=5):
    past_matches = df[(df['date'] < date) & ((df['home_team'] == team) | (df['away_team'] == team))].sort_values(by='date', ascending=False).head(n_matches)
    if len(past_matches) == 0:
        return 0.0, 0.0, 0.0
    
    points = 0
    goals_scored = 0
    goals_conceded = 0
    
    for _, match in past_matches.iterrows():
        if match['home_team'] == team:
            goals_scored += match['home_score']
            goals_conceded += match['away_score']
            if match['home_score'] > match['away_score']: points += 3
            elif match['home_score'] == match['away_score']: points += 1
        else:
            goals_scored += match['away_score']
            goals_conceded += match['home_score']
            if match['away_score'] > match['home_score']: points += 3
            elif match['away_score'] == match['home_score']: points += 1
                
    return points / len(past_matches), goals_scored / len(past_matches), goals_conceded / len(past_matches)

def prepare_dataset(df):
    print("Preparing ML dataset with advanced features (this takes a minute)...")
    # Take matches from 2018 onwards for training
    df_recent = df[df['date'] >= '2018-01-01'].copy()
    
    # Drop rows with missing scores (e.g. postponed or future matches)
    df_recent = df_recent.dropna(subset=['home_score', 'away_score'])
    
    # Target variable: 2 = Home Win, 1 = Draw, 0 = Away Win
    conditions = [
        (df_recent['home_score'] > df_recent['away_score']),
        (df_recent['home_score'] == df_recent['away_score']),
        (df_recent['home_score'] < df_recent['away_score'])
    ]
    df_recent['outcome'] = np.select(conditions, [2, 1, 0])
    team_stats = pd.read_csv('data/team_stats.csv')
    valid_teams = team_stats['team'].tolist()
    
    df_recent = df_recent[df_recent['home_team'].isin(valid_teams) & df_recent['away_team'].isin(valid_teams)].copy()
    
    team_stats = team_stats.set_index('team')
    
    features_list = []
    
    for idx, row in df_recent.iterrows():
        ht = row['home_team']
        at = row['away_team']
        date = row['date']
        
        # We only predict matches where both teams are in our valid_teams list
        if ht not in valid_teams or at not in valid_teams:
            continue
            
        hf, hgs, hgc = calculate_form(df, date, ht)
        af, ags, agc = calculate_form(df, date, at)
        
        # Fallback for teams not in our 48 list
        ht_ovr = team_stats.loc[ht]['squad_ovr'] if ht in team_stats.index else 70.0
        at_ovr = team_stats.loc[at]['squad_ovr'] if at in team_stats.index else 70.0
        
        features_list.append({
            'home_form': hf, 'home_gs_avg': hgs, 'home_gc_avg': hgc,
            'away_form': af, 'away_gs_avg': ags, 'away_gc_avg': agc,
            'home_squad_ovr': ht_ovr,
            'away_squad_ovr': at_ovr,
            'ovr_diff': ht_ovr - at_ovr,
            'neutral': int(row['neutral']),
            'home_goals_actual': row['home_score'], # Target for xG model
            'away_goals_actual': row['away_score']  # Target for xG model
        })
        
    df_features = pd.DataFrame(features_list)
    df_final = pd.concat([df_recent[['date', 'home_team', 'away_team', 'outcome']].reset_index(drop=True), df_features], axis=1)
    
    return df_final

if __name__ == "__main__":
    os.makedirs('data', exist_ok=True)
    generate_real_players()
    df = fetch_results()
    processed_df = prepare_dataset(df)
    processed_df.to_csv('data/processed_matches.csv', index=False)
    print("Advanced dataset saved to data/processed_matches.csv")
