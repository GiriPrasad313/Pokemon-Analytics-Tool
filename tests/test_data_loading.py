"""
Test data loading functionality
Basic tests to ensure the database and data loading works correctly
"""
import sys
import os
import sqlite3

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from utils.common import load_pokemon_data


def test_database_exists():
    """Test that the database file exists"""
    db_path = os.path.join(project_root, 'pokefresh.db')
    assert os.path.exists(db_path), "Database file pokefresh.db not found"
    print("[PASS] Database file exists")


def test_database_connection():
    """Test that we can connect to the database"""
    db_path = os.path.join(project_root, 'pokefresh.db')
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        conn.close()
        assert len(tables) > 0, "No tables found in database"
        print(f"[PASS] Database connection successful, found {len(tables)} tables")
    except Exception as e:
        raise AssertionError(f"Failed to connect to database: {str(e)}")


def test_load_pokemon_data():
    """Test that the load_pokemon_data function works"""
    try:
        pokemon_df, abilities_df, moves_df, pokemon_abilities, pokemon_moves = load_pokemon_data()
        
        # Check that we got DataFrames back
        assert pokemon_df is not None, "Pokemon DataFrame is None"
        assert abilities_df is not None, "Abilities DataFrame is None" 
        assert moves_df is not None, "Moves DataFrame is None"
        
        # Check that DataFrames have data
        assert len(pokemon_df) > 0, "Pokemon DataFrame is empty"
        assert len(abilities_df) > 0, "Abilities DataFrame is empty"
        assert len(moves_df) > 0, "Moves DataFrame is empty"
        
        print(f"[PASS] Data loaded successfully:")
        print(f"  - {len(pokemon_df)} Pokemon")
        print(f"  - {len(abilities_df)} Abilities")
        print(f"  - {len(moves_df)} Moves")
        
    except Exception as e:
        raise AssertionError(f"Failed to load Pokemon data: {str(e)}")


def test_pokemon_data_structure():
    """Test that Pokemon data has expected columns"""
    pokemon_df, _, _, _, _ = load_pokemon_data()
    
    # Check for core columns that should exist (based on actual database structure)
    required_columns = ['id', 'name', 'type1', 'hp', 'attack', 'defense', 'sp_attack', 'sp_defense', 'speed']
    
    for col in required_columns:
        assert col in pokemon_df.columns, f"Missing required column: {col}"
    
    print("[PASS] Pokemon data structure is correct")


def test_gen1_pokemon_count():
    """Test that we have approximately the right number of Gen 1 Pokemon"""
    pokemon_df, _, _, _, _ = load_pokemon_data()
    
    # Gen 1 has 151 Pokemon, but we might have some variations
    assert 140 <= len(pokemon_df) <= 160, f"Expected ~151 Gen 1 Pokemon, got {len(pokemon_df)}"
    print(f"[PASS] Gen 1 Pokemon count is reasonable: {len(pokemon_df)}")


def run_all_tests():
    """Run all basic data tests"""
    print("Running basic data loading tests...\n")
    
    tests = [
        test_database_exists,
        test_database_connection, 
        test_load_pokemon_data,
        test_pokemon_data_structure,
        test_gen1_pokemon_count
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
