import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, classification_report, mean_squared_error
import pickle
import os

def train():
    print("Loading advanced data...")
    try:
        df = pd.read_csv('data/training_features.csv')
    except FileNotFoundError:
        print("Data not found. Please run feature_builder.py first.")
        return

    # Features now include real Elo ratings and StatsBomb xG metrics
    features = [
        'home_form', 'home_gs_avg', 'home_gc_avg',
        'away_form', 'away_gs_avg', 'away_gc_avg',
        'home_elo', 'away_elo', 'elo_diff',
        'home_sb_xg', 'away_sb_xg',
        'neutral'
    ]
    X = df[features]
    
    # Target 1: Match Outcome (0=Away, 1=Draw, 2=Home)
    y_outcome = df['outcome']
    
    # Target 2 & 3: Goals Scored (for xG)
    y_home_goals = df['home_goals_actual']
    y_away_goals = df['away_goals_actual']

    print("Splitting data...")
    X_train, X_test, yo_train, yo_test, yhg_train, yhg_test, yag_train, yag_test = train_test_split(
        X, y_outcome, y_home_goals, y_away_goals, test_size=0.2, random_state=42
    )

    print("Training Outcome Classifier...")
    model_outcome = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=6)
    model_outcome.fit(X_train, yo_train)
    
    y_pred = model_outcome.predict(X_test)
    accuracy = accuracy_score(yo_test, y_pred)
    print(f"Outcome Accuracy: {accuracy:.4f}")
    
    print("Training xG Regressors...")
    model_xg_home = RandomForestRegressor(n_estimators=100, random_state=42, max_depth=5)
    model_xg_home.fit(X_train, yhg_train)
    
    model_xg_away = RandomForestRegressor(n_estimators=100, random_state=42, max_depth=5)
    model_xg_away.fit(X_train, yag_train)

    print("Saving models...")
    os.makedirs('models', exist_ok=True)
    with open('models/model.pkl', 'wb') as f:
        pickle.dump({
            'model_outcome': model_outcome,
            'model_xg_home': model_xg_home,
            'model_xg_away': model_xg_away,
            'features': features
        }, f)
    print("Models saved to models/model.pkl")

if __name__ == "__main__":
    train()
