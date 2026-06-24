import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import pickle
import json
import numpy as np
import time
import base64
import os
from src.simulator import create_groups, simulate_group_stage, advance_to_knockouts, simulate_knockout
from src.template_parser import inject_player_profile, extract_main_layout

def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()

def set_png_as_page_bg(png_file):
    if os.path.exists(png_file):
        bin_str = get_base64_of_bin_file(png_file)
        page_bg_img = f'''
        <style>
        .stApp {{
            background-image: url("data:image/png;base64,{bin_str}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
            animation: panBg 120s linear infinite;
        }}
        @keyframes panBg {{
            0% {{ background-position: 0% 50%; }}
            50% {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}
        .stApp::before {{
            content: "";
            position: absolute;
            top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(10, 10, 10, 0.90); /* Darker overlay */
            backdrop-filter: blur(50px); /* Massive blur */
            -webkit-backdrop-filter: blur(50px);
            z-index: -1;
        }}
        </style>
        '''
        st.markdown(page_bg_img, unsafe_allow_html=True)

st.set_page_config(page_title="FIFA 2026 Simulator", page_icon="🏆", layout="wide")
set_png_as_page_bg("assets/player_montage_bg.png")

# Custom CSS for Premium Stitch UI
st.markdown("""
<style>
    /* Obsidian Dark Mode */
    .stApp { background-color: #0A0A0A; color: #FFFFFF; }
    
    /* Typography */
    h1, h2, h3, h4, h5, h6 { 
        font-family: 'Montserrat', sans-serif; 
        font-weight: 700; 
        color: #FFFFFF; 
        letter-spacing: -0.02em;
    }
    p, span, div { font-family: 'Inter', sans-serif; }
    
    /* Glassmorphic Containers */
    .glass-card {
        background: rgba(18, 18, 18, 0.8);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.5);
        backdrop-filter: blur(40px);
        -webkit-backdrop-filter: blur(40px);
        transition: transform 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275), box-shadow 0.3s ease, border-color 0.3s ease;
    }
    .glass-card:hover {
        transform: translateY(-8px) scale(1.01);
        box-shadow: 0 15px 35px rgba(0, 242, 255, 0.2), 0 0 20px rgba(255, 215, 0, 0.1);
        border-color: rgba(255, 215, 0, 0.4);
    }
    
    /* Neon Text Accents */
    .text-gold { color: #FFD700 !important; text-shadow: 0 0 10px rgba(255,215,0,0.5); }
    .text-cyan { color: #00F2FF !important; text-shadow: 0 0 10px rgba(0,242,255,0.5); }
    
    /* Pulsing Champion Animation */
    @keyframes pulseGlow {
        0% { text-shadow: 0 0 20px rgba(255, 215, 0, 0.2); transform: scale(1); }
        50% { text-shadow: 0 0 40px rgba(255, 215, 0, 0.8), 0 0 60px rgba(255, 215, 0, 0.4); transform: scale(1.05); }
        100% { text-shadow: 0 0 20px rgba(255, 215, 0, 0.2); transform: scale(1); }
    }
    .champion-text { animation: pulseGlow 3s infinite alternate; display: inline-block; }

    /* Premium Streamlit Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #1e3a8a 0%, #00f2ff 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-family: 'Montserrat', sans-serif !important;
        font-weight: 800 !important;
        text-transform: uppercase !important;
        letter-spacing: 2px !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 15px rgba(0, 242, 255, 0.3) !important;
    }
    .stButton > button:hover {
        transform: translateY(-3px) !important;
        box-shadow: 0 10px 25px rgba(0, 242, 255, 0.6) !important;
        filter: brightness(1.2) !important;
    }
    
    /* Turn Streamlit Tabs into Interactive Cards */
    button[data-baseweb="tab"] {
        background: rgba(18, 18, 18, 0.6) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 12px !important;
        padding: 15px 20px !important;
        margin-right: 15px !important;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.5) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        transition: transform 0.3s ease, box-shadow 0.3s ease, border-color 0.3s ease !important;
        min-height: 80px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    button[data-baseweb="tab"]:hover {
        transform: translateY(-5px) !important;
        box-shadow: 0 10px 25px rgba(0, 242, 255, 0.2), 0 0 15px rgba(255, 215, 0, 0.1) !important;
        border-color: rgba(255, 215, 0, 0.5) !important;
    }
    button[data-baseweb="tab"] > div[data-testid="stMarkdownContainer"] > p {
        font-family: 'Montserrat', sans-serif !important;
        font-weight: 800 !important;
        font-size: 1.1rem !important;
        color: #A0A0A0 !important;
        margin: 0 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, rgba(30,58,138,0.9) 0%, rgba(0,242,255,0.2) 100%) !important;
        border-color: #00F2FF !important;
        box-shadow: 0 0 20px rgba(0, 242, 255, 0.4) !important;
        transform: scale(1.02) !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] > div[data-testid="stMarkdownContainer"] > p {
        color: #FFFFFF !important;
        text-shadow: 0 0 10px rgba(255, 255, 255, 0.5) !important;
    }
    
    /* Custom Progress Bars */
    .stProgress > div > div > div > div {
        background-image: linear-gradient(to right, #1E3A8A, #00F2FF);
    }
    
    /* Selectbox styling */
    .stSelectbox label { color: #FFD700; font-weight: 600; letter-spacing: 0.05em; }
    div[data-baseweb="select"] > div { 
        background-color: #121212; 
        border: 1px solid rgba(255, 215, 0, 0.3); 
        border-radius: 8px;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] { gap: 24px; }
    .stTabs [data-baseweb="tab"] { 
        padding-right: 16px; padding-left: 16px; 
        font-size: 16px; font-weight: 600;
    }
    .stTabs [aria-selected="true"] { color: #FFD700 !important; border-bottom-color: #FFD700 !important; }
    
    /* Metrics */
    div[data-testid="stMetricValue"] { font-family: 'Montserrat', sans-serif; font-size: 40px; font-weight: 900; letter-spacing: -0.04em; color: #FFD700; }
    div[data-testid="stMetricLabel"] { font-size: 14px; font-weight: 600; letter-spacing: 0.05em; color: #A0A0A0; }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def load_models():
    try:
        with open('models/model.pkl', 'rb') as f:
            data = pickle.load(f)
            return data['model_outcome'], data['model_xg_home'], data['model_xg_away'], data['features']
    except FileNotFoundError:
        return None, None, None, None

@st.cache_data
def load_data():
    try:
        df = pd.read_csv('data/training_features.csv')
        df['date'] = pd.to_datetime(df['date'])
        players = pd.read_csv('data/player_features_final.csv')
        team_stats = pd.read_csv('data/team_features_final.csv').set_index('team')
        with open('data/hybrid_bracket.json', 'r') as f:
            hybrid_bracket = json.load(f)
        return df, players, team_stats, hybrid_bracket
    except FileNotFoundError:
        return None, None, None, None

model_outcome, model_xg_home, model_xg_away, features = load_models()
df, df_players, df_team_stats, hybrid_data = load_data()

if model_outcome is None or df is None or df_team_stats is None:
    st.warning("⚠️ Data not found! The backend is currently processing it. Please wait a minute and refresh.")
    st.stop()

TEAMS_2026 = df_team_stats.index.tolist()

def get_latest_stats(team):
    team_matches = df[(df['home_team'] == team) | (df['away_team'] == team)].sort_values(by='date', ascending=False)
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

def get_last_5_form(team, df):
    matches = df[(df['home_team'] == team) | (df['away_team'] == team)].sort_values(by='date', ascending=False).head(5)
    results = []
    for _, row in matches.iterrows():
        is_home = (row['home_team'] == team)
        if row['outcome'] == 2:
            results.append("W" if is_home else "L")
        elif row['outcome'] == 0:
            results.append("L" if is_home else "W")
        else:
            results.append("D")
    return " ".join(results) if results else "N/A"

def get_h2h(team_a, team_b, df):
    h2h = df[((df['home_team'] == team_a) & (df['away_team'] == team_b)) | ((df['home_team'] == team_b) & (df['away_team'] == team_a))]
    a_wins = 0
    b_wins = 0
    draws = 0
    for _, row in h2h.iterrows():
        if row['outcome'] == 1: draws += 1
        elif row['home_team'] == team_a and row['outcome'] == 2: a_wins += 1
        elif row['home_team'] == team_a and row['outcome'] == 0: b_wins += 1
        elif row['home_team'] == team_b and row['outcome'] == 2: b_wins += 1
        elif row['home_team'] == team_b and row['outcome'] == 0: a_wins += 1
    return f"{a_wins}W - {draws}D - {b_wins}W (in {len(h2h)} matches)"

latest_stats = {team: get_latest_stats(team) for team in TEAMS_2026}

def style_group_table(df_g):
    def highlight_row(row):
        idx = row.name
        # Advanced sleek styling for tables
        if idx == 0 or idx == 1: return ['background: linear-gradient(90deg, rgba(30,58,138,0.4) 0%, rgba(10,10,10,0) 100%); border-left: 4px solid #00F2FF;'] * len(row)
        if idx == 2: return ['background: linear-gradient(90deg, rgba(255,215,0,0.2) 0%, rgba(10,10,10,0) 100%); border-left: 4px solid #FFD700;'] * len(row)
        return ['background-color: rgba(20,20,20,0.5); opacity: 0.6;'] * len(row)
    return df_g.style.apply(highlight_row, axis=1)

st.markdown("<h1 style='text-align: center; margin-bottom: 0;'><span class='text-gold'>FIFA World Cup 2026</span> Simulator</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #A0A0A0; margin-bottom: 2rem;'>Powered by Machine Learning & StatsBomb xG</p>", unsafe_allow_html=True)

tab_home, tab1, tab2, tab3, tab4 = st.tabs(["🌟 Home", "🔮 Match Predictor", "📈 Hybrid Prediction", "🎲 Stochastic Simulator", "⭐ Player Hub"])

with tab_home:
    # Inject a clean cinematic startup banner using the generated background
    clean_startup_html = """
    <div style="position: relative; width: 100%; height: 80vh; border-radius: 16px; overflow: hidden; display: flex; align-items: center; justify-content: center; box-shadow: 0 0 40px rgba(255,215,0,0.1);">
        <img style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0.4; filter: blur(4px);" 
             src="https://lh3.googleusercontent.com/aida-public/AB6AXuA9y5cRuu_kuuEUtJ0QbZkwdBqRxTdUlC1eY3jeBXnu-x1q_izlIj-V3Q4EBATX6sf1KC3VH68I7b7ftvmidMPVydaMDvr8aqKd5GvrET3CFUsSuJa0xoz6lqlbKSeQ2k2xQUZ_MbH6HAvQrzKQlrqFid7ThCnQagdkQzLIdaCn51GnilOcjU9YewRg81G2xZZbnarMfQNe5EvvRxwkM68AQTHzJhvdNjYkGfsZJsrB_BodDqEJwSj9DMrTwytudzDv-RyvSUKZN_yz">
        <div style="position: relative; z-index: 10; text-align: center;">
            <h1 style="font-family: 'Montserrat', sans-serif; font-size: 5rem; font-weight: 900; color: #FFD700; text-shadow: 0 4px 20px rgba(0,0,0,0.8); margin: 0; line-height: 1.1;">FIFA 2026</h1>
            <h2 style="font-family: 'Montserrat', sans-serif; font-size: 2.5rem; color: #FFFFFF; letter-spacing: 4px; text-shadow: 0 4px 10px rgba(0,0,0,0.8); margin: 0;">ELITE SIMULATOR</h2>
            <div style="margin-top: 30px;">
                <p style="color: #00F2FF; font-family: 'Inter', sans-serif; font-size: 1.2rem; text-transform: uppercase; letter-spacing: 2px;">Powered by Machine Learning</p>
            </div>
        </div>
        <div style="position: absolute; bottom: 0; left: 0; width: 100%; height: 50%; background: linear-gradient(to top, #0A0A0A, transparent); z-index: 1;"></div>
    </div>
    """
    st.markdown(clean_startup_html, unsafe_allow_html=True)

with tab1:
    st.markdown("<div class='glass-card' style='padding: 15px; margin-bottom: 20px;'><h3 style='margin:0; color:#FFD700;'>🔮 Match Insights</h3><p style='color:#A0A0A0; margin:0;'>Predict any head-to-head fixture using our ML models.</p></div>", unsafe_allow_html=True)
    all_teams = sorted(TEAMS_2026)
    col1, col2, col3 = st.columns([2, 1, 2])
    with col1: team_a = st.selectbox("Team A", all_teams, index=all_teams.index("Argentina"), key='ta')
    with col3: team_b = st.selectbox("Team B", all_teams, index=all_teams.index("France"), key='tb')
    with col2: st.markdown("<h2 style='text-align: center; margin-top: 1.5rem;' class='text-gold'>VS</h2>", unsafe_allow_html=True)
        
    if team_a != team_b:
        a_stats = latest_stats[team_a]
        b_stats = latest_stats[team_b]
        
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        
        form_a = get_last_5_form(team_a, df)
        form_b = get_last_5_form(team_b, df)
        h2h_stat = get_h2h(team_a, team_b, df)
        
        c1.markdown(f"<p class='text-cyan' style='margin:0; font-size: 1.5rem;'><b>{team_a}</b></p><p style='color:#A0A0A0; margin-bottom: 5px;'>Elo: {a_stats['elo_rating']:.0f} | Form: {a_stats['form']:.2f} pts/g</p><p style='color:#FFFFFF; font-weight:bold;'>Last 5: <span class='text-gold'>{form_a}</span></p>", unsafe_allow_html=True)
        c2.markdown(f"<p class='text-cyan' style='margin:0; font-size: 1.5rem;'><b>{team_b}</b></p><p style='color:#A0A0A0; margin-bottom: 5px;'>Elo: {b_stats['elo_rating']:.0f} | Form: {b_stats['form']:.2f} pts/g</p><p style='color:#FFFFFF; font-weight:bold;'>Last 5: <span class='text-gold'>{form_b}</span></p>", unsafe_allow_html=True)
        
        st.markdown(f"<div style='text-align: center; margin-top: 15px; padding: 10px; background: rgba(255,215,0,0.1); border-radius: 8px;'><p style='margin:0; color:#A0A0A0; text-transform: uppercase; font-size: 12px; letter-spacing: 2px;'>Historical Head-to-Head</p><h3 style='margin:0;' class='text-gold'>{h2h_stat}</h3></div><br>", unsafe_allow_html=True)
        
        if st.button("Simulate Match 🚀", use_container_width=True):
            input_data = pd.DataFrame([{
                'home_form': a_stats['form'], 'home_gs_avg': a_stats['gs_avg'], 'home_gc_avg': a_stats['gc_avg'],
                'away_form': b_stats['form'], 'away_gs_avg': b_stats['gs_avg'], 'away_gc_avg': b_stats['gc_avg'],
                'home_elo': a_stats['elo_rating'], 'away_elo': b_stats['elo_rating'],
                'elo_diff': a_stats['elo_rating'] - b_stats['elo_rating'],
                'home_sb_xg': a_stats['sb_xg_per_game'], 'away_sb_xg': b_stats['sb_xg_per_game'],
                'neutral': 1
            }])
            
            prob = model_outcome.predict_proba(input_data)[0]
            xg_a = max(0, model_xg_home.predict(input_data)[0])
            xg_b = max(0, model_xg_away.predict(input_data)[0])
            
            st.markdown("<hr style='border-color: rgba(255,255,255,0.1);'>", unsafe_allow_html=True)
            st.markdown(f"<h2 style='text-align: center;'>Expected Goals (xG): {team_a} <span class='text-cyan'>{xg_a:.2f} - {xg_b:.2f}</span> {team_b}</h2>", unsafe_allow_html=True)
            
            prob_cols = st.columns(3)
            with prob_cols[0]:
                st.markdown(f"#### {team_b} Win")
                st.markdown(f"<h3 class='text-gold'>{prob[0]*100:.1f}%</h3>", unsafe_allow_html=True)
                st.progress(float(prob[0]))
            with prob_cols[1]:
                st.markdown("#### Draw")
                st.markdown(f"<h3 class='text-gold'>{prob[1]*100:.1f}%</h3>", unsafe_allow_html=True)
                st.progress(float(prob[1]))
            with prob_cols[2]:
                st.markdown(f"#### {team_a} Win")
                st.markdown(f"<h3 class='text-gold'>{prob[2]*100:.1f}%</h3>", unsafe_allow_html=True)
                st.progress(float(prob[2]))
        st.markdown("</div>", unsafe_allow_html=True)

with tab2:
    st.markdown("<div class='glass-card' style='padding: 15px; margin-bottom: 20px;'><h3 style='margin:0; color:#FFD700;'>📈 Definitive Bracket (Hybrid)</h3><p style='color:#A0A0A0; margin:0;'>Based on real-world current standings. High-confidence favorites advance automatically; close matches are stochastic.</p></div>", unsafe_allow_html=True)
    if hybrid_data:
        df_group_standings = pd.DataFrame(hybrid_data['group_standings'])
        st.markdown("<div class='glass-card'><h4>Final Group Stage Standings</h4></div>", unsafe_allow_html=True)
        
        group_names = sorted(df_group_standings['group'].unique())
        for i in range(0, len(group_names), 3):
            cols = st.columns(3)
            for j in range(3):
                if i+j < len(group_names):
                    g = group_names[i+j]
                    with cols[j]:
                        st.markdown(f"<h5 class='text-gold'>Group {g}</h5>", unsafe_allow_html=True)
                        g_df = df_group_standings[df_group_standings['group'] == g][['team', 'pts', 'gd', 'gf']].reset_index(drop=True)
                        g_df.columns = ['Team', 'Points', 'GD', 'GF']
                        st.dataframe(style_group_table(g_df), use_container_width=True, hide_index=True)
                        
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"<div class='glass-card' style='text-align: center; border-color: #FFD700; box-shadow: 0 0 30px rgba(255,215,0,0.3); padding: 40px;'><h1 class='champion-text' style='font-size: 5rem; color: #FFD700; margin-bottom:10px;'>🏆 {hybrid_data['winner']} 🏆</h1><p style='font-size: 1.8rem; color: #00F2FF; font-weight: bold; text-transform: uppercase; letter-spacing: 4px;'>2026 World Cup Champions</p></div><br>", unsafe_allow_html=True)
        
        st.markdown("<div class='glass-card' style='margin-top: 20px;'><h4 style='color:#00F2FF; margin:0;'>Knockout Bracket Pathway</h4></div>", unsafe_allow_html=True)
        for round_data in reversed(hybrid_data['knockout_bracket']):
            with st.expander(f"{round_data['round']} matches", expanded=False):
                for m in round_data['matches']:
                    res_text = f"{m['t1']} {m['res']['a_goals']} - {m['res']['b_goals']} {m['t2']}"
                    if 'penalties' in m['res']: res_text += f" ({m['res']['penalties']} penalties)"
                    st.markdown(f"<div style='background: rgba(20,20,20,0.5); padding: 10px; border-left: 3px solid #00F2FF; margin-bottom: 10px; border-radius: 4px;'><span class='text-cyan' style='font-weight:bold;'>{m['res']['winner']} advances</span> <br> <span style='color:#A0A0A0;'>{res_text}</span></div>", unsafe_allow_html=True)
    else:
        st.warning("No hybrid prediction data found!")

with tab3:
    st.markdown("<div class='glass-card' style='padding: 15px; margin-bottom: 20px;'><h3 style='margin:0; color:#FFD700;'>🎲 Stochastic Chaos Simulator</h3><p style='color:#A0A0A0; margin:0;'>Throws out the real-world standings and animates a fully random tournament timeline.</p></div>", unsafe_allow_html=True)
    if st.button("Roll the Dice! 🎲", type="primary", use_container_width=True):
        anim_placeholder = st.empty()
        
        anim_placeholder.markdown("<div class='glass-card'><h3 style='text-align:center;'><span class='text-cyan'>● LIVE</span> Simulating Group Stages...</h3></div>", unsafe_allow_html=True)
        groups = create_groups(TEAMS_2026)
        df_standings, group_matches = simulate_group_stage(groups, model_outcome, model_xg_home, model_xg_away, latest_stats)
        time.sleep(2.0) # Fake animation delay
        
        advanced_teams = advance_to_knockouts(df_standings)
        bracket, winner = simulate_knockout(advanced_teams, model_outcome, model_xg_home, model_xg_away, latest_stats)
        
        for round_data in bracket:
            anim_placeholder.markdown(f"<div class='glass-card'><h3 style='text-align:center;'><span class='text-cyan'>● LIVE</span> Simulating {round_data['round']}...</h3></div>", unsafe_allow_html=True)
            time.sleep(1.5)
            
        anim_placeholder.empty()
        st.balloons()
        st.markdown(f"<div class='glass-card' style='text-align: center; border-color: #FFD700;'><h1 style='font-size: 4rem; color: #FFD700;'>🏆 {winner} 🏆</h1><p style='font-size: 1.5rem;'>Wins this alternate timeline!</p></div>", unsafe_allow_html=True)

with tab4:
    st.markdown("### Player Hub & Path to Glory")
    
    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("#### 🚀 Team 'Path to Glory'")
        path_team = st.selectbox("Select a Team to trace their definitive Hybrid path:", sorted(TEAMS_2026))
        
        if hybrid_data:
            team_g = pd.DataFrame(hybrid_data['group_standings'])
            t_row = team_g[team_g['team'] == path_team]
            if len(t_row) > 0:
                rank = t_row.index[0] % 4 + 1
                group_name = t_row['group'].values[0]
                pts = t_row['pts'].values[0]
                st.markdown(f"<p style='color:#00F2FF; font-weight:bold;'>Group Stage: Finished rank {rank} in Group {group_name} ({pts} pts)</p>", unsafe_allow_html=True)
                
                eliminated = False
                for round_data in hybrid_data['knockout_bracket']:
                    for m in round_data['matches']:
                        if m['t1'] == path_team or m['t2'] == path_team:
                            opp = m['t2'] if m['t1'] == path_team else m['t1']
                            res = m['res']
                            if res['winner'] == path_team:
                                st.markdown(f"<p><b>{round_data['round']}</b>: Defeated {opp} <span class='text-gold'>({res['a_goals']}-{res['b_goals']})</span></p>", unsafe_allow_html=True)
                            else:
                                st.markdown(f"<p style='color:#FF5555;'><b>{round_data['round']}</b>: Eliminated by {opp} ({res['a_goals']}-{res['b_goals']})</p>", unsafe_allow_html=True)
                                eliminated = True
                    if eliminated: break
                if not eliminated and hybrid_data['winner'] == path_team:
                    st.markdown("<h3 class='champion-text text-gold' style='margin-top: 20px;'>🏆 WON THE WORLD CUP!</h3>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("#### 🥇 Golden Boot Favorites")
        if hybrid_data:
            goal_counts = {p: 0 for p in df_players['name']}
            def dist_goals(team, goals):
                scorers = df_players[(df_players['team'] == team) & (df_players['position'].isin(['FWD', 'MID']))]
                if len(scorers) > 0 and goals > 0:
                    probs = scorers['overall'] / scorers['overall'].sum()
                    chosen = np.random.choice(scorers['name'], size=goals, p=probs)
                    for c in chosen: goal_counts[c] += 1
            
            for round_data in hybrid_data['knockout_bracket']:
                for m in round_data['matches']:
                    dist_goals(m['t1'], m['res']['a_goals'])
                    dist_goals(m['t2'], m['res']['b_goals'])
                    
            goals_df = pd.DataFrame(list(goal_counts.items()), columns=['Player', 'Goals'])
            goals_df = goals_df.merge(df_players[['name', 'team', 'position', 'overall']], left_on='Player', right_on='name')
            goals_df = goals_df[goals_df['Goals'] > 0].sort_values(by=['Goals', 'overall'], ascending=[False, False]).head(3)
            
            if len(goals_df) >= 3:
                m1, m2, m3 = st.columns(3)
                m1.metric(label=f"🥇 {goals_df.iloc[0]['Player']} ({goals_df.iloc[0]['team']})", value=goals_df.iloc[0]['Goals'])
                m2.metric(label=f"🥈 {goals_df.iloc[1]['Player']} ({goals_df.iloc[1]['team']})", value=goals_df.iloc[1]['Goals'])
                m3.metric(label=f"🥉 {goals_df.iloc[2]['Player']} ({goals_df.iloc[2]['team']})", value=goals_df.iloc[2]['Goals'])
        st.markdown("</div>", unsafe_allow_html=True)
        
    st.markdown("#### Detailed Player Profiles")
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    view_team = st.selectbox("Select Team Roster", sorted(TEAMS_2026))
    squad = df_players[df_players['team'] == view_team].sort_values(by='overall', ascending=False)
    selected_player = st.selectbox("Select Player Profile", squad['name'].tolist())
    
    if selected_player:
        p_data = squad[squad['name'] == selected_player].iloc[0]
        pc1, pc2 = st.columns([1, 2])
        with pc1:
            st.markdown(f"<h2 class='text-gold'>{p_data['name']}</h2>", unsafe_allow_html=True)
            st.markdown(f"**Position:** {p_data['position']}<br>**Team:** {view_team}", unsafe_allow_html=True)
        with pc2:
            st.write("Overall")
            st.progress(int(p_data['overall']))
            st.write("Attack")
            st.progress(int(p_data['attack']))
            st.write("Defense")
            st.progress(int(p_data['defense']))
    st.markdown("</div>", unsafe_allow_html=True)
