import subprocess
import time
import sys
import os
import requests

def wait_for_server(url, timeout=30):
    start = time.time()
    while time.time() - start < timeout:
        try:
            requests.get(url)
            return True
        except requests.exceptions.ConnectionError:
            time.sleep(1)
    return False

def kill_port(port):
    import os
    try:
        # Find PID
        cmd = f"netstat -ano | findstr :{port}"
        result = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, text=True)
        if result.stdout:
            lines = result.stdout.strip().split('\n')
            for line in lines:
                parts = line.strip().split()
                if len(parts) > 4:
                    pid = parts[-1]
                    if pid != '0':
                         print(f"🛑 Killing process on port {port} (PID: {pid})")
                         subprocess.run(f"taskkill /PID {pid} /F", shell=True)
                         time.sleep(1)
    except Exception as e:
        print(f"⚠️ Error killing port {port}: {e}")

def run_test():
    kill_port(5000)

    print("🚀 Starting Backend in MOCK MODE...")
    # Start backend as subprocess
    backend = subprocess.Popen(
        [sys.executable, "main.py", "--mock-camera", "tests/sample_face.jpg"],
        cwd=os.getcwd(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    try:
        print("⏳ Waiting for backend to initialize...")
        if wait_for_server("http://127.0.0.1:5000/stats"):
            print("✅ Backend is ready!")
        else:
            print("❌ Backend failed to start.")
            # Print stderr
            print(backend.stderr.read().decode())
            return
            
        print("🧪 Running Playwright Tests...")
        result = subprocess.run([sys.executable, "-m", "pytest", "tests/test_detection.py", "-v"])
        
        if result.returncode == 0:
            print("\n✅ SUCCESS: detection logic works on static image.")
        else:
            print("\n❌ FAILURE: Detection logic failed even on perfect image.")
            
    finally:
        print("🛑 Stopping Backend...")
        backend.terminate()
        backend.wait()

if __name__ == "__main__":
    run_test()
