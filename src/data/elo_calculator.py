import pandas as pd
import numpy as np

def calculate_elo(df_matches, initial_rating=1500, k=40):
    elo_ratings = {}
    
    # Sort matches by date chronologically
    df_matches = df_matches.sort_values(by='date').reset_index(drop=True)
    
    for _, row in df_matches.iterrows():
        ht = row['home_team']
        at = row['away_team']
        
        if ht not in elo_ratings:
            elo_ratings[ht] = initial_rating
        if at not in elo_ratings:
            elo_ratings[at] = initial_rating
            
        r_home = elo_ratings[ht]
        r_away = elo_ratings[at]
        
        # Win probabilities
        p_home = 1 / (1 + 10 ** ((r_away - r_home) / 400))
        p_away = 1 - p_home
        
        # Match result: 1 for home win, 0.5 for draw, 0 for away win
        if row['home_score'] > row['away_score']:
            s_home, s_away = 1, 0
        elif row['home_score'] == row['away_score']:
            s_home, s_away = 0.5, 0.5
        else:
            s_home, s_away = 0, 1
            
        # Update ratings
        elo_ratings[ht] = r_home + k * (s_home - p_home)
        elo_ratings[at] = r_away + k * (s_away - p_away)
        
    return elo_ratings

def build_elo_features():
    print("Fetching international results for Elo calculation...")
    url = "https://raw.githubusercontent.com/martj42/international_results/master/results.csv"
    df = pd.read_csv(url)
    df['date'] = pd.to_datetime(df['date'])
    
    # Calculate Elo ratings based on entire history
    print("Computing historical Elo ratings...")
    elo_dict = calculate_elo(df)
    
    df_elo = pd.DataFrame(list(elo_dict.items()), columns=['team', 'elo_rating'])
    
    # Normalize Elo to a 1-100 scale for comparison to FIFA OVR, where 2100 ~ 95, 1200 ~ 60
    # Linear mapping: (elo - 1200) / (2100 - 1200) * 35 + 60
    df_elo['derived_ovr'] = ((df_elo['elo_rating'] - 1200) / (2100 - 1200) * 35) + 60
    df_elo['derived_ovr'] = np.clip(df_elo['derived_ovr'], 40, 95).astype(int)
    
    df_elo.to_csv('data/team_features_elo.csv', index=False)
    print("Saved team_features_elo.csv")

if __name__ == "__main__":
    build_elo_features()
