import pandas as pd
import numpy as np

def build_features():
    print("Building final features...")
    # Load separate datasets
    df_elo = pd.read_csv('data/team_features_elo.csv').set_index('team')
    df_sb = pd.read_csv('data/team_features_statsbomb.csv').set_index('team')
    df_rosters = pd.read_csv('data/2026_rosters.csv')
    
    # --- 1. Team Final Features ---
    # Merge Elo and StatsBomb
    # Use left join from df_elo, because not all 48 teams have statsbomb data
    df_teams = df_elo.copy()
    
    # Fill missing statsbomb data with median values
    median_xg = df_sb['sb_xg_per_game'].median()
    median_shots = df_sb['sb_shots_per_game'].median()
    median_passes = df_sb['sb_passes_per_game'].median()
    
    df_teams['sb_xg_per_game'] = df_teams.index.map(df_sb['sb_xg_per_game']).fillna(median_xg)
    df_teams['sb_shots_per_game'] = df_teams.index.map(df_sb['sb_shots_per_game']).fillna(median_shots)
    df_teams['sb_passes_per_game'] = df_teams.index.map(df_sb['sb_passes_per_game']).fillna(median_passes)
    
    df_teams = df_teams.reset_index()
    df_teams.to_csv('data/team_features_final.csv', index=False)
    
    # --- 2. Player Final Features ---
    # Generate deterministic player stats based entirely on Team Elo, eliminating random 'fake' data
    # We will use the 'derived_ovr' from Elo as the team base.
    players = []
    
    for _, row in df_rosters.iterrows():
        team = row['team']
        pos = row['position']
        
        team_base_ovr = df_elo.loc[team]['derived_ovr'] if team in df_elo.index else 70
        
        # Deterministic adjustments (no randomness):
        # We can rank players by internal ID to give a deterministic spread (e.g., star players get +3, reserves get -3)
        # Simply use player_id % 7 - 3 to get a deterministic spread between -3 and +3
        spread = (row['player_id'] % 7) - 3 
        ovr = int(np.clip(team_base_ovr + spread, 50, 96))
        
        if pos == "GK":
            att, dfn = int(ovr * 0.2), int(ovr * 1.1)
        elif pos == "DEF":
            att, dfn = int(ovr * 0.6), int(ovr * 1.1)
        elif pos == "MID":
            att, dfn = int(ovr * 1.0), int(ovr * 0.9)
        else:
            att, dfn = int(ovr * 1.15), int(ovr * 0.3)
            
        players.append({
            "player_id": row['player_id'],
            "name": row['name'],
            "team": team,
            "position": pos,
            "overall": min(ovr, 96),
            "attack": min(att, 96),
            "defense": min(dfn, 96),
            "goals_scored_tournament": 0
        })
        
    pd.DataFrame(players).to_csv('data/player_features_final.csv', index=False)
    
    # --- 3. Match History Features ---
    print("Fetching historical match results for ML dataset...")
    df_matches = pd.read_csv("https://raw.githubusercontent.com/martj42/international_results/master/results.csv")
    df_matches['date'] = pd.to_datetime(df_matches['date'])
    
    # Take matches from 2018 onwards for training
    df_recent = df_matches[df_matches['date'] >= '2018-01-01'].copy()
    df_recent = df_recent.dropna(subset=['home_score', 'away_score'])
    
    conditions = [
        (df_recent['home_score'] > df_recent['away_score']),
        (df_recent['home_score'] == df_recent['away_score']),
        (df_recent['home_score'] < df_recent['away_score'])
    ]
    df_recent['outcome'] = np.select(conditions, [2, 1, 0])
    
    valid_teams = df_teams['team'].tolist()
    df_recent = df_recent[df_recent['home_team'].isin(valid_teams) & df_recent['away_team'].isin(valid_teams)].copy()
    
    df_teams_idx = df_teams.set_index('team')
    
    def calculate_form(df, date, team, n_matches=5):
        past_matches = df[(df['date'] < date) & ((df['home_team'] == team) | (df['away_team'] == team))].sort_values(by='date', ascending=False).head(n_matches)
        if len(past_matches) == 0: return 0.0, 0.0, 0.0
        points, goals_scored, goals_conceded = 0, 0, 0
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
    
    features_list = []
    
    for idx, row in df_recent.iterrows():
        ht = row['home_team']
        at = row['away_team']
        date = row['date']
        
        if ht not in valid_teams or at not in valid_teams:
            continue
            
        hf, hgs, hgc = calculate_form(df_matches, date, ht)
        af, ags, agc = calculate_form(df_matches, date, at)
        
        # New real metrics instead of random base stats
        ht_elo = df_teams_idx.loc[ht]['elo_rating']
        at_elo = df_teams_idx.loc[at]['elo_rating']
        
        ht_xg = df_teams_idx.loc[ht]['sb_xg_per_game']
        at_xg = df_teams_idx.loc[at]['sb_xg_per_game']
        
        features_list.append({
            'home_form': hf, 'home_gs_avg': hgs, 'home_gc_avg': hgc,
            'away_form': af, 'away_gs_avg': ags, 'away_gc_avg': agc,
            'home_elo': ht_elo,
            'away_elo': at_elo,
            'elo_diff': ht_elo - at_elo,
            'home_sb_xg': ht_xg,
            'away_sb_xg': at_xg,
            'neutral': int(row['neutral']),
            'home_goals_actual': row['home_score'],
            'away_goals_actual': row['away_score']
        })
        
    df_features = pd.DataFrame(features_list)
    df_final = pd.concat([df_recent[['date', 'home_team', 'away_team', 'outcome']].reset_index(drop=True), df_features], axis=1)
    
    df_final.to_csv('data/training_features.csv', index=False)
    print("Final team, player, and training features built and separated.")

if __name__ == "__main__":
    build_features()
