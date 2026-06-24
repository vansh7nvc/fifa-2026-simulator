# 🏆 FIFA World Cup 2026 Elite Simulator

![FIFA 2026 Banner](assets/player_montage_bg.png)

Welcome to the **FIFA World Cup 2026 Elite Simulator**, an advanced, machine learning-powered tournament prediction dashboard built with Python and Streamlit. This project fuses historical performance data, dynamic Elo ratings, and advanced expected goals (xG) metrics from StatsBomb to deliver a fully comprehensive simulation of the upcoming 2026 World Cup.

---

## ✨ Key Features

### 1. 🔮 Match Predictor (Head-to-Head)
Select any two teams from the 2026 roster and simulate a head-to-head matchup.
- Generates precise win/draw/loss probabilities using a trained **Random Forest Classifier**.
- Estimates exact scorelines using **Poisson distributions** driven by dual **Random Forest Regressors** predicting home and away xG.
- Displays recent 5-match form and historical head-to-head records.

### 2. 📈 Hybrid Prediction Bracket
A "best of both worlds" deterministic prediction of the entire tournament bracket.
- Pulls live/current Group Standings and simulates the remaining group stage fixtures.
- **Threshold Logic**: High-confidence favorites advance deterministically, while closely matched games are resolved stochastically to preserve the magic of the cup.
- Automatically plots the 32-team knockout bracket from the Round of 32 to the Grand Final.

### 3. 🎲 Stochastic Monte Carlo Simulator
Experience the chaos of football.
- Simulates the entire tournament using weighted probabilities.
- Re-run the simulator to see different timeline outcomes where underdogs can make deep runs based on the variance of Poisson distributions.

### 4. ⭐ Player Hub
Explore the stars of the 2026 World Cup.
- Displays detailed statistics, current clubs, and positions for world-class players using a premium glassmorphic UI.

---

## 🧠 Machine Learning Architecture

The prediction engine relies on three core machine learning models trained on extensive historical international match data.

### Features Engineered
- `home_form` / `away_form`: Rolling 5-match form index.
- `home_gs_avg` / `away_gs_avg`: Rolling average goals scored.
- `home_gc_avg` / `away_gc_avg`: Rolling average goals conceded.
- `home_elo` / `away_elo`: Dynamic Elo rating tracking historical strength.
- `elo_diff`: Absolute difference in team Elo ratings.
- `home_sb_xg` / `away_sb_xg`: StatsBomb Expected Goals per game metrics.
- `neutral`: Boolean flag for neutral stadium venues (always true for World Cup simulations).

### Models
1. **Outcome Classifier (`RandomForestClassifier`)**
   - Predicts the outcome class (0: Away Win, 1: Draw, 2: Home Win).
   - Accuracy: ~`75-80%` on historical international knockout fixtures.
   - Outputs probability distributions used for stochastic weighting.

2. **Home/Away xG Regressors (`RandomForestRegressor` x2)**
   - Predicts the exact Expected Goals (xG) for Team A and Team B.
   - The xG is then fed into a **Poisson Distribution** (`numpy.random.poisson`) to generate realistic, integer-based final scorelines.

---

## 📊 Data Sources

- **FBref / Sports Reference**: Core match results and historical international fixture data.
- **StatsBomb**: Advanced Expected Goals (xG) and player underlying metrics.
- **FIFA / World Football Elo Ratings**: Historical team strength indexing.

---

## 🚀 Installation & Setup

1. **Clone the Repository**
   ```bash
   git clone https://github.com/vansh7nvc/fifa-2026-simulator.git
   cd fifa-2026-simulator
   ```

2. **Create a Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Dashboard**
   ```bash
   streamlit run app.py
   ```
   *The app will be available locally at `http://localhost:8501`*

---

## 🎨 UI/UX Design

The application utilizes a premium "Dark Obsidian & Gold" UI tailored specifically for a cinematic sports broadcast aesthetic. 
- **Glassmorphism**: Fully customized Streamlit CSS replacing native elements with glowing, blurred glass cards (`backdrop-filter`).
- **Interactive Micro-animations**: Components scale and cast dynamic neon shadows on hover.
- **Streamlit Tabs**: Re-engineered using CSS to function as large interactive navigation cards.

---

*Built with ❤️ for the beautiful game.*
