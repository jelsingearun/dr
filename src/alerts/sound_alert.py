import threading
import time

class SoundAlert:
    def __init__(self):
        self._thread = None
        self._stop_event = threading.Event()
        self.engine = None

        # Load voice message from env
        import os
        from dotenv import load_dotenv
        load_dotenv()
        self.default_message = os.getenv("VOICE_ALERT_MESSAGE", "Wake up! Drowsiness detected.")
        
    def play(self, message=None):
        if message is None:
            message = self.default_message
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._speak, args=(message,), daemon=True)
        self._thread.start()

    def _speak(self, message):
        try:
            import pyttsx3
            if self.engine is None:
                self.engine = pyttsx3.init()
                # Configure voice check
                self.engine.setProperty('rate', 150)
                self.engine.setProperty('volume', 1.0)
            
            # Speak the message 3 times
            for _ in range(3):
                if self._stop_event.is_set():
                    break
                self.engine.say(message)
                self.engine.runAndWait()
                time.sleep(0.5)
                
        except Exception as e:
            print(f"Voice alert failed: {e}")
            # Fallback to beeps
            try:
                import winsound
                for _ in range(3):
                    winsound.Beep(1200, 300)
                    time.sleep(0.1)
            except:
                print("\a" * 3)

