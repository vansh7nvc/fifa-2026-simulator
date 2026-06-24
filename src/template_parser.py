from bs4 import BeautifulSoup

def extract_main_layout(html_path):
    """
    Reads a Stitch HTML export, extracts the <head> (for Tailwind) 
    and the <main> block (to remove Sidebars/Topbars), and returns a clean HTML string.
    """
    with open(html_path, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f.read(), 'html.parser')
        
    head = soup.find('head')
    main = soup.find('main')
    
    # We need to remove any explicit left margins on the main container 
    # since we stripped the sidebar
    if main:
        if 'class' in main.attrs:
            classes = main['class']
            # Remove margin-left if it exists
            classes = [c for c in classes if not c.startswith('md:ml-') and not c.startswith('ml-')]
            main['class'] = classes

    # Wrap in a clean body
    clean_html = f"""
    <!DOCTYPE html>
    <html class="dark" lang="en">
    {str(head)}
    <body class="bg-background text-on-background font-body-md min-h-screen overflow-x-hidden p-0 m-0">
        {str(main) if main else "<h1>No Main Element Found</h1>"}
    </body>
    </html>
    """
    return clean_html

def inject_player_profile(html_path, player_name, player_team, player_pos, ovr, atk, dfn, minutes, xg, shots):
    """
    Replaces static text in the player profile with dynamic ML data.
    """
    html_content = extract_main_layout(html_path)
    
    # Simple String Replacements for the template
    html_content = html_content.replace("Kylian <br>Mbappé", player_name.replace(" ", " <br>"))
    html_content = html_content.replace("Kylian Mbappé", player_name)
    html_content = html_content.replace(">France<", f">{player_team}<")
    html_content = html_content.replace("Forward • #10", f"{player_pos} • Rating: {ovr}")
    
    # Stats: The original had 6, 2, 420, 5.2, 14
    html_content = html_content.replace(">6<", f">{ovr}<") # Overall
    html_content = html_content.replace(">Goals<", ">Overall<")
    
    html_content = html_content.replace(">2<", f">{atk}<") # Attack
    html_content = html_content.replace(">Assists<", ">Attack<")
    
    html_content = html_content.replace(">420<", f">{dfn}<") # Defense
    html_content = html_content.replace(">Minutes<", ">Defense<")
    
    html_content = html_content.replace(">5.2<", f">{xg:.1f}<") # xG
    html_content = html_content.replace(">14<", f">{shots}<") # Shots
    
    return html_content
