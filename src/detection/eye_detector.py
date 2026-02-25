from src.features.ear_calculator import EARCalculator
from src.utils.helpers import distance

# MediaPipe FaceMesh eye landmark indices (approximate)
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

class EyeModule:
    def compute_ears(self, frame, landmarks, ear_calc: EARCalculator):
        try:
            if not landmarks or len(landmarks) < 400:
                return 0.0, 0.0, []
            
            le_pts = [landmarks[i] for i in LEFT_EYE]
            re_pts = [landmarks[i] for i in RIGHT_EYE]
            
            # Validate points are valid tuples
            for pt in le_pts + re_pts:
                if not isinstance(pt, tuple) or len(pt) < 2:
                    return 0.0, 0.0, []
            
            ear_l = ear_calc.ear(le_pts)
            ear_r = ear_calc.ear(re_pts)
            
            # Eye centers (for overlay)
            lc = ( (le_pts[0][0]+le_pts[3][0])//2, (le_pts[0][1]+le_pts[3][1])//2 )
            rc = ( (re_pts[0][0]+re_pts[3][0])//2, (re_pts[0][1]+re_pts[3][1])//2 )
            return ear_l, ear_r, [lc, rc]
        except Exception as e:
            print(f"Eye detection error: {e}")
            return 0.0, 0.0, []
