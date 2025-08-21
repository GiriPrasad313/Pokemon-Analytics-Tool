"""
Quick performance measurement for project report
"""
import time
import sys
import os
import sqlite3

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from src.team_builder.core.team_analyzer import TeamAnalyzer

def measure_performance():
    print("=== PERFORMANCE ANALYSIS ===")
    
    # Initialize analyzer
    start = time.time()
    analyzer = TeamAnalyzer()
    init_time = time.time() - start
    print(f"TeamAnalyzer initialization: {init_time:.3f} seconds")
    
    # Single Pokemon analysis
    start = time.time()
    single_result = analyzer.analyze_team(['bulbasaur'])
    single_time = time.time() - start
    print(f"Single Pokemon analysis: {single_time:.3f} seconds")
    
    # Full team analysis
    test_team = ['bulbasaur', 'charmander', 'squirtle', 'pikachu', 'pidgey', 'caterpie']
    start = time.time()
    team_result = analyzer.analyze_team(test_team)
    team_time = time.time() - start
    print(f"Full team (6 Pokemon) analysis: {team_time:.3f} seconds")
    
    # Recommendation generation (need Pokemon IDs, not names)
    # Get some Pokemon IDs first
    conn = sqlite3.connect('pokefresh.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM pokemon WHERE name IN ('bulbasaur', 'charmander', 'squirtle') LIMIT 3")
    team_ids = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    start = time.time()
    if team_ids:  # Only if we found some Pokemon IDs
        recommendations = analyzer.get_pokemon_recommendations(team_ids, max_recommendations=10)
        rec_time = time.time() - start
        print(f"Pokemon recommendations (top 10): {rec_time:.3f} seconds")
    else:
        print("Pokemon recommendations: Could not find Pokemon IDs")
    
    # Memory usage estimation (Python process info)
    import psutil
    import os
    process = psutil.Process(os.getpid())
    memory_info = process.memory_info()
    print(f"Current memory usage: {memory_info.rss / 1024 / 1024:.1f} MB")

if __name__ == "__main__":
    measure_performance()
