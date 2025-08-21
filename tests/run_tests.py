"""
Comprehensive test runner for Pokefresh application
Runs all tests and saves results to a file
"""
import sys
import os
import time
from datetime import datetime

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Import test modules
from tests.test_data_loading import run_all_tests as run_data_tests
from tests.test_team_analyzer import run_all_tests as run_analyzer_tests
from tests.test_utilities import run_all_tests as run_utility_tests
from tests.test_performance import run_all_tests as run_performance_tests


class TestResultCapture:
    """Capture test output for logging"""
    def __init__(self):
        self.output = []
        
    def write(self, text):
        self.output.append(text)
        sys.__stdout__.write(text)
        
    def flush(self):
        sys.__stdout__.flush()


def save_test_results(results, execution_time):
    """Save test results to a file with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    results_dir = os.path.join(project_root, 'tests', 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    filename = f"test_results_{date_str}.txt"
    filepath = os.path.join(results_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("POKEFRESH TEST RESULTS\n")
        f.write("=" * 60 + "\n")
        f.write(f"Timestamp: {timestamp}\n")
        f.write(f"Execution Time: {execution_time:.2f} seconds\n")
        f.write(f"Total Test Suites: {results['total']}\n")
        f.write(f"Passed: {results['passed']}\n")
        f.write(f"Failed: {results['failed']}\n")
        f.write(f"Success Rate: {results['success_rate']:.1f}%\n")
        f.write("=" * 60 + "\n\n")
        
        # Write captured output
        f.write("DETAILED OUTPUT:\n")
        f.write("-" * 60 + "\n")
        for line in results['output']:
            f.write(line)
        
    return filepath


def main():
    """Run all tests and save results"""
    print("Starting Pokefresh Test Suite...")
    print("=" * 50)
    
    # Capture output
    original_stdout = sys.stdout
    capture = TestResultCapture()
    sys.stdout = capture
    
    start_time = time.time()
    
    test_suites = [
        ("Data Loading Tests", run_data_tests),
        ("Team Analyzer Tests", run_analyzer_tests),
        ("Utility Tests", run_utility_tests),
        ("Performance Tests", run_performance_tests)
    ]
    
    total_passed = 0
    total_failed = 0
    suite_results = []
    
    for suite_name, test_func in test_suites:
        print(f"\n{suite_name}")
        print("=" * len(suite_name))
        
        try:
            success = test_func()
            if success:
                suite_results.append(f"[PASS] {suite_name}")
                total_passed += 1
            else:
                suite_results.append(f"[FAIL] {suite_name}")
                total_failed += 1
        except Exception as e:
            print(f"[FAIL] {suite_name}: {str(e)}")
            suite_results.append(f"[FAIL] {suite_name}: {str(e)}")
            total_failed += 1
    
    end_time = time.time()
    execution_time = end_time - start_time
    
    # Restore stdout
    sys.stdout = original_stdout
    
    # Calculate results
    total_tests = total_passed + total_failed
    success_rate = (total_passed / total_tests * 100) if total_tests > 0 else 0
    
    results = {
        'total': total_tests,
        'passed': total_passed,
        'failed': total_failed,
        'success_rate': success_rate,
        'output': capture.output
    }
    
    # Print summary to console
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    for result in suite_results:
        print(result)
    print("-" * 50)
    print(f"Total Test Suites: {total_tests}")
    print(f"Passed: {total_passed}")
    print(f"Failed: {total_failed}")
    print(f"Success Rate: {success_rate:.1f}%")
    print(f"Execution Time: {execution_time:.2f} seconds")
    
    # Save results to file
    filepath = save_test_results(results, execution_time)
    print(f"\nTest results saved to: {filepath}")
    
    return total_failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
