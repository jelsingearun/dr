import cv2
import numpy as np

try:
    import mediapipe as mp
    try:
        FaceMesh = mp.solutions.face_mesh.FaceMesh
    except AttributeError:
        import mediapipe.python.solutions.face_mesh as mp_face_mesh
        FaceMesh = mp_face_mesh.FaceMesh
    MEDIAPIPE_OK = True
except (ImportError, AttributeError) as e:
    print(f"MediaPipe import error: {e}")
    MEDIAPIPE_OK = False
    FaceMesh = None

class FaceDetector:
    def __init__(self):
        print(f"DEBUG: Initializing FaceDetector... MediaPipe OK? {MEDIAPIPE_OK}")
        if MEDIAPIPE_OK and FaceMesh:
            try:
                self.face_mesh = FaceMesh(
                    max_num_faces=1,
                    refine_landmarks=True,
                    min_detection_confidence=0.2, # Lowered for low light/grainy cam
                    min_tracking_confidence=0.2,
                )
                print("DEBUG: FaceMesh initialized successfully")
            except Exception as e:
                print(f"Warning: FaceMesh creation failed: {e}")
                self.face_mesh = None
        else:
            print("ERROR: MediaPipe library not available")
            self.face_mesh = None

    def detect(self, frame):
        if frame is None or self.face_mesh is None:
            return []
        
        try:
            h, w = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = self.face_mesh.process(rgb)
            
            # DEBUG: Print frame details once per sec (approx)
            # if np.random.rand() < 0.05:
            #    print(f"DEBUG: Processing frame shape: {frame.shape}, Mean brightness: {np.mean(frame)}")

            if not res or not res.multi_face_landmarks:
                # DEBUG: Uncomment to trace
                # print("DEBUG: No face landmarks detected by MediaPipe")
                return []
            
            lm = res.multi_face_landmarks[0].landmark
            
            # Validate landmarks before returning
            if not self._validate_landmarks(lm, h, w):
                # print("DEBUG: Landmarks failed validation check")
                return []
            
            pts = [(int(p.x*w), int(p.y*h)) for p in lm]
            return pts
        except Exception as e:
            print(f"Face detection error: {e}")
            return []

    def _validate_landmarks(self, landmarks, h, w):
        """Validate landmarks are within reasonable bounds"""
        # Relaxed checks
        out_of_bounds = 0
        for lm in landmarks:
            if lm.x < -0.5 or lm.x > 1.5 or lm.y < -0.5 or lm.y > 1.5:
                out_of_bounds += 1
        
        if out_of_bounds > 10:
             # print(f"DEBUG: Too many landmarks out of bounds: {out_of_bounds}")
             return False

        # Basic sanity check - at least some landmarks should be in frame
        # Relaxed to 200 (approx 40% of face)
        in_frame_count = sum(1 for lm in landmarks if -0.2 <= lm.x <= 1.2 and -0.2 <= lm.y <= 1.2)
        if in_frame_count < 200: 
            # print(f"DEBUG: Too few landmarks in frame: {in_frame_count}")
            return False
        
        return True
