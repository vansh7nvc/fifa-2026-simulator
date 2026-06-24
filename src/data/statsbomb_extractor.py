import urllib.request
import json
import pandas as pd
import os
import concurrent.futures

def fetch_events_for_match(match_id, base_url):
    events_url = f"{base_url}events/{match_id}.json"
    try:
        events_data = urllib.request.urlopen(events_url, timeout=10).read().decode('utf-8')
        events = json.loads(events_data)
        
        team_stats = {}
        for event in events:
            if 'team' not in event: continue
            team_name = event['team']['name']
            if team_name == 'United States': team_name = 'USA'
            
            if team_name not in team_stats:
                team_stats[team_name] = {'shots': 0, 'xg_total': 0.0, 'passes': 0}
                
            type_name = event['type']['name']
            if type_name == 'Shot':
                team_stats[team_name]['shots'] += 1
                team_stats[team_name]['xg_total'] += event.get('shot', {}).get('statsbomb_xg', 0.0)
            elif type_name == 'Pass':
                team_stats[team_name]['passes'] += 1
                
        return match_id, team_stats
    except Exception as e:
        print(f"Error fetching match {match_id}: {e}")
        return match_id, None

def fetch_statsbomb_world_cup_metrics():
    print("Fetching World Cup events from StatsBomb Open Data...")
    base_url = "https://raw.githubusercontent.com/statsbomb/open-data/master/data/"
    season_ids = [106] # Just 2022 to save time and prevent timeouts
    
    match_ids = []
    
    for season in season_ids:
        matches_url = f"{base_url}matches/43/{season}.json"
        try:
            matches_data = urllib.request.urlopen(matches_url, timeout=10).read().decode('utf-8')
            matches = json.loads(matches_data)
            match_ids.extend([m['match_id'] for m in matches])
        except Exception as e:
            print(f"Could not load matches for season {season}: {e}")
            continue
            
    print(f"Discovered {len(match_ids)} matches. Downloading events concurrently...")
    
    team_metrics = {}
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(fetch_events_for_match, mid, base_url): mid for mid in match_ids}
        for i, future in enumerate(concurrent.futures.as_completed(futures)):
            mid, stats = future.result()
            if stats:
                for team_name, data in stats.items():
                    if team_name not in team_metrics:
                        team_metrics[team_name] = {'matches': set(), 'shots': 0, 'xg_total': 0.0, 'passes': 0}
                    
                    team_metrics[team_name]['matches'].add(mid)
                    team_metrics[team_name]['shots'] += data['shots']
                    team_metrics[team_name]['xg_total'] += data['xg_total']
                    team_metrics[team_name]['passes'] += data['passes']
            if (i+1) % 10 == 0:
                print(f"Processed {i+1}/{len(match_ids)} matches...")
                
    final_metrics = []
    for team, metrics in team_metrics.items():
        games = len(metrics['matches'])
        if games > 0:
            final_metrics.append({
                'team': team,
                'sb_xg_per_game': metrics['xg_total'] / games,
                'sb_shots_per_game': metrics['shots'] / games,
                'sb_passes_per_game': metrics['passes'] / games
            })
            
    df = pd.DataFrame(final_metrics)
    name_mapping = {'USA': 'United States'}
    df['team'] = df['team'].replace(name_mapping)
    df.to_csv('data/team_features_statsbomb.csv', index=False)
    print(f"Saved statsbomb metrics for {len(df)} teams.")

if __name__ == "__main__":
    fetch_statsbomb_world_cup_metrics()
