"""
Test runner for Pokemon Analytics application
Runs all basic tests and provides a summary
"""
import sys
import os
import time

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from tests.test_data_loading import run_all_tests as run_data_tests
from tests.test_team_analyzer import run_all_tests as run_analyzer_tests
from tests.test_utilities import run_all_tests as run_utility_tests
from tests.test_performance import run_all_tests as run_performance_tests


def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)


def print_summary(results):
    """Print test summary"""
    total_suites = len(results)
    passed_suites = sum(1 for result in results.values() if result)
    failed_suites = total_suites - passed_suites
    
    print_header("TEST SUMMARY")
    
    for suite_name, passed in results.items():
        status = "PASSED" if passed else "FAILED"
        symbol = "✓" if passed else "✗"
        print(f"{symbol} {suite_name}: {status}")
    
    print(f"\nOverall: {passed_suites}/{total_suites} test suites passed")
    
    if failed_suites == 0:
        print("\nAll tests passed! The application appears to be working correctly.")
        return True
    else:
        print(f"\n{failed_suites} test suite(s) failed. Please check the output above.")
        return False


def main():
    """Run all test suites"""
    print("Pokemon Analytics - Basic Test Suite")
    print("Running basic functionality tests...")
    
    start_time = time.time()
    
    # Define test suites
    test_suites = [
        ("Data Loading Tests", run_data_tests),
        ("Team Analyzer Tests", run_analyzer_tests), 
        ("Utility Tests", run_utility_tests),
        ("Performance Tests", run_performance_tests)
    ]
    
    results = {}
    
    # Run each test suite
    for suite_name, test_function in test_suites:
        print_header(suite_name)
        try:
            success = test_function()
            results[suite_name] = success
        except Exception as e:
            print(f"Unexpected error in {suite_name}: {str(e)}")
            results[suite_name] = False
    
    # Print summary
    end_time = time.time()
    elapsed = end_time - start_time
    
    success = print_summary(results)
    
    print(f"\nTests completed in {elapsed:.2f} seconds")
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
