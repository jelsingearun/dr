
import sys
import os
from pathlib import Path

# Add the project root to sys.path
project_root = Path(r"c:\Users\Admin\React\RealTime_driver_drowsiness_detection")
sys.path.append(str(project_root))

try:
    from main import run_system_checks, load_configs
    from src.database.db import db_instance
    from src.utils.logger import get_logger

    logger = get_logger()

    print("--- Running System Checks ---")
    checks_passed = run_system_checks()
    print(f"System Checks Passed: {checks_passed}")

    print("\n--- Verifying Database Connection ---")
    db_connected = db_instance.connect()
    print(f"Database Connected: {db_connected}")

    if checks_passed and db_connected:
        print("\nSUMMARY: Backend environment appears to be working properly.")
    else:
        print("\nSUMMARY: Backend environment has issues.")
        if not checks_passed:
            print("- System checks failed.")
        if not db_connected:
            print("- Database connection failed.")

except Exception as e:
    print(f"Error during verification: {e}")
    import traceback
    traceback.print_exc()
