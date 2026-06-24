import urllib.request
import pandas as pd
import json
import os

def fetch_2026_groups():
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
                    groups[group_name].append(gt)
        return groups
    except Exception as e:
        print(f"Error fetching groups: {e}")
        return {}

def fetch_2026_squads():
    url = 'https://raw.githubusercontent.com/openfootball/worldcup/master/more/2026_squads.txt'
    try:
        data = urllib.request.urlopen(url).read().decode('utf-8', errors='replace')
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
                        if pos == 'FW': pos = 'FWD'
                        elif pos == 'DF': pos = 'DEF'
                        teams[current_team].append({'name': name, 'position': pos})
        return teams
    except Exception as e:
        print(f"Error fetching openfootball squads: {e}")
        return {}

def build_openfootball_datasets():
    os.makedirs('data', exist_ok=True)
    groups = fetch_2026_groups()
    with open('data/2026_groups.json', 'w') as f:
        json.dump(groups, f, indent=4)
        
    squads = fetch_2026_squads()
    players = []
    player_id = 1
    
    # We only include players whose team is in the groups list
    valid_teams = [t for g in groups.values() for t in g]
    
    for team, squad in squads.items():
        if team not in valid_teams:
            continue
            
        for p in squad:
            players.append({
                "player_id": player_id,
                "name": p['name'],
                "team": team,
                "position": p['position']
            })
            player_id += 1
            
    df_players = pd.DataFrame(players)
    df_players.to_csv('data/2026_rosters.csv', index=False)
    print(f"Saved {len(valid_teams)} teams and {len(players)} players.")

if __name__ == "__main__":
    build_openfootball_datasets()
