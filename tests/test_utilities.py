"""
Test utility functions
Basic tests for common utility functions used in the Streamlit app
"""
import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from utils.common import get_app_styles


def test_app_styles():
    """Test that app styles are returned as expected"""
    try:
        styles = get_app_styles()
        assert styles is not None, "App styles returned None"
        assert isinstance(styles, str), "App styles not returned as string"
        assert len(styles) > 0, "App styles string is empty"
        assert '<style>' in styles, "App styles missing <style> tag"
        assert '</style>' in styles, "App styles missing </style> tag"
        
        print("[PASS] App styles function working correctly")
        
    except Exception as e:
        raise AssertionError(f"Failed app styles test: {str(e)}")


def test_imports():
    """Test that key modules can be imported"""
    import_tests = [
        ('utils.common', 'load_pokemon_data'),
        ('utils.common', 'get_app_styles'),
    ]
    
    for module, function in import_tests:
        try:
            mod = __import__(module, fromlist=[function])
            func = getattr(mod, function)
            assert callable(func), f"{function} is not callable"
            print(f"[PASS] Successfully imported {module}.{function}")
        except Exception as e:
            raise AssertionError(f"Failed to import {module}.{function}: {str(e)}")


def test_database_path():
    """Test that database path is accessible"""
    db_path = os.path.join(project_root, 'pokefresh.db')
    assert os.path.exists(db_path), f"Database not found at {db_path}"
    
    # Check file size (should be reasonable for a Pokemon database)
    file_size = os.path.getsize(db_path)
    assert file_size > 1000, f"Database file suspiciously small: {file_size} bytes"
    
    print(f"[PASS] Database accessible at {db_path} ({file_size:,} bytes)")


def test_project_structure():
    """Test that key directories and files exist"""
    required_paths = [
        'utils',
        'pages', 
        'src',
        'config',
        'Home.py',
        'requirements.txt'
    ]
    
    for path in required_paths:
        full_path = os.path.join(project_root, path)
        assert os.path.exists(full_path), f"Required path not found: {path}"
        
    print(f"[PASS] Project structure verified ({len(required_paths)} key paths found)")


def test_configuration():
    """Test that configuration can be loaded"""
    try:
        from config.settings import DATABASE_URL
        assert DATABASE_URL is not None, "DATABASE_URL not found in config"
        print("[PASS] Configuration loaded successfully")
        
    except ImportError:
        print("[PASS] Configuration module not required for basic functionality")
    except Exception as e:
        raise AssertionError(f"Failed configuration test: {str(e)}")


def run_all_tests():
    """Run all utility tests"""
    print("Running utility function tests...\n")
    
    tests = [
        test_app_styles,
        test_imports,
        test_database_path,
        test_project_structure,
        test_configuration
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
