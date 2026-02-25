import subprocess
import time
import sys
import os

def run_tests():
    print("[RUNNER] Starting DriverGuard AI server for testing...")
    
    server_process = subprocess.Popen(
        [sys.executable, "-u", "main.py", "--mock-camera", "Recording 2026-02-19 161023.mp4"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    ready = False
    start_time = time.time()
    timeout = 300  # Increased timeout to 300 seconds (5 mins) for slow imports/checks
    
    print("[RUNNER] Waiting for server to initialize...")
    while time.time() - start_time < timeout:
        line = server_process.stdout.readline()
        if not line:
            break
        print(f"[Server] {line.strip()}")
        if "Web server running at http://0.0.0.0:5000" in line or "Web server running at http://127.0.0.1:5000" in line:
            ready = True
            break
            
    if not ready:
        print("[RUNNER] FAILED: Server failed to start or timeout reached.")
        server_process.terminate()
        return False
        
    print("[RUNNER] SUCCESS: Server is up! Running E2E tests...")
    
    overall_success = True
    
    try:
        # 1. Run e2e_tests.py
        print("\n[RUNNER] >>> Running tests/e2e_tests.py <<<")
        test_result_1 = subprocess.run(
            [sys.executable, "tests/e2e_tests.py"],
            capture_output=True, # We might want to stream this if it's long, but capture is okay for summary
            text=True
        )
        print(test_result_1.stdout)
        print(test_result_1.stderr)
        
        if test_result_1.returncode != 0:
            print("[RUNNER] FAILED: tests/e2e_tests.py failed.")
            overall_success = False
        else:
            print("[RUNNER] PASSED: tests/e2e_tests.py passed.")

        # 2. Run test_frontend_playwright.py
        print("\n[RUNNER] >>> Running tests/test_frontend_playwright.py <<<")
        test_result_2 = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/test_frontend_playwright.py"],
            capture_output=True,
            text=True
        )
        print(test_result_2.stdout)
        print(test_result_2.stderr)

        if test_result_2.returncode != 0:
            print("[RUNNER] FAILED: tests/test_frontend_playwright.py failed.")
            overall_success = False
        else:
            print("[RUNNER] PASSED: tests/test_frontend_playwright.py passed.")

        if overall_success:
            print("[RUNNER] 🎉 All test suites passed successfully!")
            return True
        else:
            print("[RUNNER] FAILED: One or more test suites failed.")
            return False
            
    finally:
        print("[RUNNER] Shutting down server...")
        server_process.terminate()
        try:
            server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_process.kill()

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
