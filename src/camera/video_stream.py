import cv2
import threading
import time
from src.utils.logger import get_logger

logger = get_logger()

class VideoStream:
    def __init__(self, device_index=0, width=640, height=480, fps=30, mock_file=None):
        self.device_index = device_index
        self.width = width
        self.height = height
        self.fps = fps
        self.cap = None
        self.mock_frame = None

        if mock_file:
            logger.info(f"🎥 Loading MOCK camera source: {mock_file}")
            mock_img = cv2.imread(mock_file)
            if mock_img is not None:
                self.mock_frame = cv2.resize(mock_img, (width, height))
            else:
                logger.error(f"❌ Failed to load mock file: {mock_file}")
        
        # Threading attributes
        self.stopped = False
        self.frame = None
        self.grabbed = False
        self.thread = None
        self.lock = threading.Lock()

    def _try_open(self, index, api=None):
        try:
            cap = cv2.VideoCapture(index, api) if api is not None else cv2.VideoCapture(index)
            if cap is None or not cap.isOpened():
                return None
            # Try to set props; ignore failures
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_FPS, self.fps)
            # Buffer size 1 to always get latest
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return cap
        except Exception:
            return None

    def start(self):
        """Start the video stream thread"""
        if self.thread is not None and self.thread.is_alive():
            logger.info("Video stream already running")
            return True

        # 1. Initialize camera
        if not self._init_camera_device():
            return False
            
        # 2. Read first frame to ensure it works
        self.grabbed, self.frame = self.cap.read()
        if not self.grabbed:
            logger.error("Failed to read initial frame from camera")
            return False

        # 3. Start background update thread
        self.stopped = False
        self.thread = threading.Thread(target=self._update, args=(), daemon=True)
        self.thread.start()
        logger.info("📷 Video stream thread started")
        return True

    def _init_camera_device(self):
        """Find and open working camera"""
        candidates = []
        has_dshow = hasattr(cv2, 'CAP_DSHOW')
        
        # Priority: Configured index + DSHOW -> Configured + Default -> Others
        if has_dshow:
            candidates.append((self.device_index, cv2.CAP_DSHOW))
        candidates.append((self.device_index, None))
        
        # Scan other indices just in case
        for idx in range(0, 3):
            if idx == self.device_index: continue
            if has_dshow:
                candidates.append((idx, cv2.CAP_DSHOW))
            candidates.append((idx, None))
            
        tried = set()
        for idx, api in candidates:
            if (idx, api) in tried: continue
            tried.add((idx, api))
            
            cap = self._try_open(idx, api)
            if cap:
                self.cap = cap
                self.device_index = idx
                backend = "DSHOW" if (has_dshow and api == cv2.CAP_DSHOW) else "DEFAULT"
                logger.info(f"Camera opened on index {idx} ({backend})")
                return True
                
        logger.error("No available camera devices found")
        return False

    def _update(self):
        """Background thread to continuously grab frames"""
        while not self.stopped:
            # Mock Camera Mode
            if self.mock_frame is not None:
                with self.lock:
                    self.frame = self.mock_frame.copy()
                    self.grabbed = True
                time.sleep(1.0 / self.fps)
                continue

            # Safety check for camera release
            if self.cap is None or not self.cap.isOpened():
                time.sleep(0.1)
                continue
                
            try:
                ret, frame = self.cap.read()
                if ret and frame is not None:
                    with self.lock:
                        self.frame = frame
                        self.grabbed = True
                else:
                    self.grabbed = False
                    # IMPORTANT: Prevent CPU spike if camera disconnects
                    time.sleep(0.1) 
            except Exception as e:
                logger.error(f"Error reading frame: {e}")
                self.grabbed = False
                time.sleep(0.5) # Longer backoff on error

    def read(self):
        """Return the most recent frame read by the thread"""
        with self.lock:
            if self.grabbed:
                return self.frame.copy() if self.frame is not None else None
            return None

    def is_opened(self):
        return self.cap is not None and self.cap.isOpened()

    def release(self):
        """Stop thread and release resources"""
        if self.stopped and self.cap is None:
            return

        self.stopped = True
        if self.thread is not None:
            self.thread.join(timeout=1.0)
            self.thread = None
            
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception as e:
                logger.error(f"Error releasing video capture: {e}")
        self.cap = None
        logger.info("Camera released")
