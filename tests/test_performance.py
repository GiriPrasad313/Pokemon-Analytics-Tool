"""
Performance tests
Basic performance validation for key operations
"""
import sys
import os
import time

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from utils.common import load_pokemon_data
from src.team_builder.core.team_analyzer import TeamAnalyzer


def test_data_loading_performance():
    """Test that data loading completes within reasonable time"""
    start_time = time.time()
    
    pokemon_df, abilities_df, moves_df, pokemon_abilities, pokemon_moves = load_pokemon_data()
    
    end_time = time.time()
    elapsed = end_time - start_time
    
    # Should load within 3 seconds (generous limit)
    assert elapsed < 3.0, f"Data loading took too long: {elapsed:.2f} seconds"
    
    print(f"[PASS] Data loading completed in {elapsed:.3f} seconds")


def test_team_analysis_performance():
    """Test that team analysis completes within reasonable time"""
    analyzer = TeamAnalyzer()
    test_team = ['bulbasaur', 'charmander', 'squirtle', 'pikachu', 'pidgey', 'caterpie']
    
    start_time = time.time()
    
    analysis = analyzer.analyze_team(test_team)
    
    end_time = time.time()
    elapsed = end_time - start_time
    
    # Should complete within 2 seconds
    assert elapsed < 2.0, f"Team analysis took too long: {elapsed:.2f} seconds"
    assert analysis is not None, "Analysis returned None"
    
    print(f"[PASS] Team analysis completed in {elapsed:.3f} seconds")


def test_multiple_analyses_performance():
    """Test performance of multiple consecutive analyses"""
    analyzer = TeamAnalyzer()
    test_teams = [
        ['bulbasaur', 'charmander', 'squirtle'],
        ['pikachu', 'pidgey', 'caterpie'],
        ['rattata', 'spearow', 'ekans']
    ]
    
    start_time = time.time()
    
    for i, team in enumerate(test_teams):
        analysis = analyzer.analyze_team(team)
        assert analysis is not None, f"Analysis {i+1} returned None"
    
    end_time = time.time()
    elapsed = end_time - start_time
    
    # Should complete all analyses within 5 seconds
    assert elapsed < 5.0, f"Multiple analyses took too long: {elapsed:.2f} seconds"
    
    avg_time = elapsed / len(test_teams)
    print(f"[PASS] Multiple analyses completed in {elapsed:.3f} seconds (avg: {avg_time:.3f}s per team)")


def test_database_query_performance():
    """Test that database queries are reasonably fast"""
    start_time = time.time()
    
    # Load data (this involves multiple database queries)
    load_pokemon_data()
    
    end_time = time.time()
    elapsed = end_time - start_time
    
    # Second load should be faster due to caching
    start_time2 = time.time()
    load_pokemon_data()
    end_time2 = time.time()
    elapsed2 = end_time2 - start_time2
    
    print(f"[PASS] First load: {elapsed:.3f}s, Second load (cached): {elapsed2:.3f}s")
    
    # Cached load should be much faster
    assert elapsed2 < elapsed, "Caching doesn't appear to be working"


def run_all_tests():
    """Run all performance tests"""
    print("Running performance tests...\n")
    
    tests = [
        test_data_loading_performance,
        test_team_analysis_performance,
        test_multiple_analyses_performance,
        test_database_query_performance
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"[FAIL] {test.__name__}: {str(e)}")
            failed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: Unexpected error: {str(e)}")
            failed += 1
    
    print(f"\nTest Results: {passed} passed, {failed} failed")
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    if not success:
        sys.exit(1)
