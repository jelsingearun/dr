# PROVIDENCE: Technical Workflow Audit & System Architecture

This document provides a definitive reconstruction of the **Real-Time Driver Drowsiness Detection System** based on a full source-code ingestion and execution flow analysis.

---

## 1. USER PERSPECTIVE WORKFLOW

The user interaction model follows a strictly gated state machine.

1.  **Authentication & Entry**: The user interacts with the **Auth.jsx** page to log in or sign up. Access to the monitoring system is restricted via `localStorage` token verification in **App.jsx**.
2.  **System Activation**: Upon entering the **Monitor.jsx** page, the system is in **Standby**. No camera resources are consumed, and no detection logic is active.
3.  **Initiating Monitoring**: The user clicks **"Start Monitoring"**.
    - **Visible Reaction**: The monitoring dashboard UI transitions from a static placeholder to a live video feed.
    - **Hidden Reaction**: The backend `detection_loop` thread begins polling the camera device and processing frames.
4.  **Real-Time Feedback**: As the driver operates the vehicle:
    - **Face Detected**: A green "Face Detected: Yes" indicator appears.
    - **Normal Operation**: Statistics (Blinks, Yawns) update every second. The status bar remains green/white.
5.  **Drowsiness Event (Trigger)**:
    - **Heuristic Trigger**: If the driver closes their eyes for > 2 seconds or yawns (sustained MAR > threshold for 5+ frames), the system enters the **DROWSY** state.
    - **Reaction**: 
        - **Visual**: A red banner "DROWSY! STAY ALERT" overlays the live video.
        - **Audio**: The frontend speaks "Attention! Drowsiness detected" (via Web Speech API).
        - **Remote**: A Telegram/WhatsApp alert is dispatched to the configured authority containing the driver's location.
6.  **Session Management**: The user can "Reset Session Data" to clear counts or "Stop Monitoring" to release the camera and pause detection.

---

## 2. FRONTEND PERSPECTIVE (`frontend/src/`)

The frontend acts as a state synchronization layer with the backend.

### A. Monitor Page Lifecycle (**Monitor.jsx**)
-   **Startup**: On mount, `setupGeolocation()` initializes `navigator.geolocation.watchPosition` to track the user.
-   **Control Loop**: When `isMonitoring` is toggled:
    -   `startMonitoring()` sends a GET request to `/start-monitoring`.
    -   `setInterval(fetchStats, 1000)` is initialized.
-   **Data Sync**: `fetchStats()` calls the `/stats` endpoint.
    -   **Consumes**: JSON payload including `status`, `blinkCountPerMin`, `yawnCount`, `drowsinessProb`, and `telegramAlert`.
    -   **Produces**: UI state updates and speech synthesis triggers.
-   **Location Sync**: Every 30 seconds (throttled), the frontend pushes latitude/longitude to the backend via `axios.post('/api/location')`.

### B. Streaming Interface
-   **File**: **Monitor.jsx**
-   **Mechanism**: A standard HTML `<img>` tag with `src="/video_feed"`.
-   **Transport**: Uses MJPEG (Multipart Mixed Replace) over HTTP.

---

## 3. BACKEND PERSPECTIVE (`main.py`, `web/`, `src/`)

The backend is a multi-threaded system orchestrating vision, ML, and I/O.

### Stage 1: System Initialization (**main.py**)
1.  **Environment Setup**: `load_dotenv()` initializes API keys; `os.environ` hides GPUs to prevent MediaPipe conflicts.
2.  **Thread Initialization**:
    -   **Thread A (Web)**: `uvicorn.run` handles HTTP requests.
    -   **Thread B (Detection)**: `detection_loop` runs autonomously.
3.  **Resource Ingestion**: `VideoStream` (OpenCV) starts a third internal thread for frame grabbing.

### Stage 2: Detection Pipeline (**main.py: detection_loop**)
For every captured frame:
1.  **Landmark Extraction**: `FaceDetector` utilizes MediaPipe FaceMesh (RGB conversion required).
2.  **Heuristic Phase**:
    -   **Eye State**: `EARCalculator` computes Ear Aspect Ratio from 12 landmarks.
    -   **Mouth State**: `MouthDetector` extracts 8 inner-lip points; `YawnDetector` calculates MAR and checks for stability/variance to distinguish talking from yawning.
    -   **Head Pose**: `HeadPoseEstimator` calculates pitch between eye midpoint and nose tip.
3.  **ML Fallback Phase**: `Predictor` gathers the `TemporalBuffer` (last 30 frames). If heuristics are inconclusive and `ENABLE_CNN_LSTM_FALLBACK=true`, the CNN-LSTM model is invoked via TensorFlow.
4.  **State Consolidation**: `fatigue_score` is calculated as a weighted sum of metrics.

### Stage 3: Alert & Overlay (**FrameHandler.py**)
1.  The `AlertManager` checks for cooling periods and triggers `winsound`/`pyttsx3` (local) or `TelegramAlert`/`WhatsAppAlert` (remote).
2.  `FrameHandler.overlay()` burns the status text and alert banners directly into the BGR frame.

---

## 4. FRAME-LEVEL DEEP DIVE (LIFECYCLE)

1.  **Origin (Camera)**: `VideoStream.py` captures a **640x480 BGR** numpy array from the hardware buffer.
2.  **Handoff (Buffer)**: The frame is stored in a thread-safe `lock` within `VideoStream`.
3.  **Ingestion (Detection)**: `FaceDetector.py` performs `cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)` for MediaPipe processing.
4.  **Metadata Association**: Detection results (landmarks) are mapped back to pixel coordinates.
5.  **Modification (Overlay)**: `FrameHandler.py` modifies the **original BGR frame** using `cv2.putText` and `cv2.rectangle` (No representation change here, just pixel mutation).
6.  **Extraction (Web)**: `fastapi_app.py`'s `gen_frames()` retrieves the modified BGR frame.
7.  **Encoding (Compression)**: `cv2.imencode('.jpg', frame)` converts the numpy array into a **JPEG byte stream**.
8.  **Transmission (Network)**: The JPEG is wrapped in a `multipart/x-mixed-replace` boundary and sent to the browser.
9.  **Memory Management**: Frames are never saved to disk during the live loop; they exist only in RAM and are overwritten by the next frame (LIFO behavior).

---

## 5. TOP 5 MOST CRITICAL CODE SECTIONS

### 1. The Two-Stage Decision Engine
-   **File**: `src/model/predictor.py`
-   **Code Snippet**:
    ```python
    def predict(self, buffer, perclos, is_yawning=False, blink_bpm=0, head_pitch_deg=0):
        status_heuristic, prob_heuristic, reason = self._predict_heuristic(...)
        if status_heuristic == "DROWSY":
            return status_heuristic, prob_heuristic
        if os.getenv("ENABLE_CNN_LSTM_FALLBACK") == "true":
            # ML call logic...
    ```
-   **Explanation**: 
    - **Line 19**: Runs hard-coded physiological heuristics first. 
    - **Line 21**: If a heuristic (like eye closure) is triggered, it IMMEDIATELY returns "DROWSY". 
    - **Line 31**: Only calls the ML model if heuristics are clean, ensuring the system remains deterministic and fast.
-   **Criticality**: This ensures vision-based safety. If it fails, a driver might have a micro-sleep that the ML model incorrectly classifies as "Normal" due to training bias.

### 2. Inner-Lip Gap Stability (False Positive Prevention)
-   **File**: `src/features/yawn_detector.py`
-   **Code Snippet**:
    ```python
    if B < self.min_inner_gap_px: return 0.0
    if variance > 0.008: return False # Talking check
    ```
-   **Explanation**: 
    - **Line 140**: Check if the vertical gap between the *inner* lips is large enough to be a yawn.
    - **Line 209**: Checks the variance of the mouth opening over time. Talking results in high variance; yawning is stable.
-   **Criticality**: Without this, the system would trigger constant "DROWSY" alerts whenever the driver speaks or sings, causing user frustration and system abandonment.

### 3. Asynchronous Streaming Generator
-   **File**: `web/fastapi_app.py`
-   **Code Snippet**:
    ```python
    def gen_frames():
        while True:
            frame = state.frame_handler.latest_frame()
            ret, buf = cv2.imencode('.jpg', frame)
            jpg = buf.tobytes()
            yield (b"--frame\r\n" + jpg + b"\r\n")
    ```
-   **Explanation**: 
    - **Line 85**: Fetches the most recent annotated frame from the detection thread.
    - **Line 90**: Real-time JPEG compression.
    - **Line 96**: Generates the boundary for the MJPEG stream.
-   **Criticality**: This connects the backend vision to the user's browser. If this block hangs, the UI freezes, and the driver loses situational awareness of the system's status.

### 4. Detection Loop Orchestration
-   **File**: `main.py`
-   **Code Snippet**:
    ```python
    while True:
        if state.monitoring_enabled:
            frame = camera.read()
            landmarks = face_detector.detect(frame)
            # update features...
            state.frame_handler.set_latest_frame(annotated)
    ```
-   **Explanation**: 
    - **Line 255**: The infinite loop powering the entire vision pipeline.
    - **Line 308**: Synchronous face detection.
    - **Line 437**: Safely updates the global state so the web server can serve the result.
-   **Criticality**: This is the heart of the system. Failure in this loop (e.g., a crash in `face_detector`) silently stops protection without warning the user.

### 5. MediaPipe FaceMesh Initialization
-   **File**: `src/detection/face_detector.py`
-   **Code Snippet**:
    ```python
    self.face_mesh = FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.2,
        min_tracking_confidence=0.2,
    )
    ```
-   **Explanation**: 
    - **Line 22-27**: Loads the MediaPipe model with specifically lowered thresholds (0.2).
-   **Criticality**: In low-light driving conditions (night time), default confidence (0.5) often fails. Lowering this ensures the system stays functional when it's needed most, though it increases the risk of landmark drift.

---

## 6. ASSUMPTIONS & RISKS

-   **Assumption [A1]**: The system assumes a 30 FPS camera. If frame rate drops below 10 FPS, the `YawnDetector`'s `consec_frames` (8) will trigger too quickly.
-   **Risk [R1]**: The system uses `threading.Lock` for camera access but depends on the OS-level `cv2.VideoCapture` stability. USB camera disconnects may cause the `VideoStream` thread to hang depending on the driver.
-   **Risk [R2]**: Heavy CPU usage by other apps may increase latency in `FaceMesh.process()`, causing a delay between the real eyelid closure and the alert.
