
import os
import sys
import time
import cv2
import numpy as np
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.alerts.sound_alert import SoundAlert
from src.alerts.telegram_alert import TelegramAlert
from src.detection.face_detector import FaceDetector
from dotenv import load_dotenv

# Load environment
load_dotenv()

def verify_sound():
    print("\n--- Verifying Sound Alert ---")
    try:
        sound = SoundAlert()
        print("Playing test sound...")
        sound.play("This is a test of the drowsiness alert system.")
        time.sleep(3) # Wait for audio to finish
        print("✅ Sound test completed (listen for audio).")
        return True
    except Exception as e:
        print(f"❌ Sound test failed: {e}")
        return False

def verify_telegram():
    print("\n--- Verifying Telegram Alert ---")
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not bot_token or not chat_id:
        print("❌ Telegram credentials missing in .env")
        print(f"   BOT_TOKEN: {'Set' if bot_token else 'Missing'}")
        print(f"   CHAT_ID: {'Set' if chat_id else 'Missing'}")
        return False
        
    try:
        telegram = TelegramAlert()
        telegram.send_message("🔔 Verification Test: System is online.")
        print("✅ Telegram message sent (check your chat).")
        return True
    except Exception as e:
        print(f"❌ Telegram test failed: {e}")
        return False

def verify_face_dectection():
    print("\n--- Verifying Face Detection ---")
    
    # Try to find a test image
    test_image_path = None
    data_dir = Path("data/raw")
    
    # Search for an image in data/raw deeply
    for ext in ["*.jpg", "*.png", "*.jpeg"]:
        images = list(data_dir.rglob(ext))
        if images:
            test_image_path = images[0]
            break
            
    if not test_image_path:
        print("⚠️ No test image found in data/raw. Creating a dummy image (will likely detect nothing).")
        # Create a black image
        monitor = np.zeros((480, 640, 3), dtype=np.uint8)
        # Draw a face-like circle to maybe trick it? unlikely without real features
        cv2.circle(monitor, (320, 240), 100, (255, 255, 255), -1) 
        frame = monitor
    else:
        print(f"Testing with image: {test_image_path}")
        frame = cv2.imread(str(test_image_path))
        
    if frame is None:
        print("❌ Failed to load image.")
        return False

    try:
        detector = FaceDetector()
        landmarks = detector.detect(frame)
        
        if landmarks:
            print(f"✅ Face detected! ({len(landmarks)} landmarks found)")
            return True
        else:
            print("⚠️ No face detected in test image.")
            return False 
    except Exception as e:
        print(f"❌ Face detection raised error: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting System Verification...")
    
    checks = {
        "Sound": verify_sound(),
        "Telegram": verify_telegram(),
        "Face Detection": verify_face_dectection()
    }
    
    print("\n--- Summary ---")
    for name, result in checks.items():
        print(f"{name}: {'✅ PASS' if result else '❌ FAIL'}")

    # If user asked for a loop, they likely want to run this repeatedly while they debug, 
    # but for now running once is sufficient validation.
