from src.utils.helpers import angle_deg

# Simple pitch estimate: vertical angle from eye mid to nose tip
NOSE_TIP = 1  # FaceMesh nose tip approx
LEFT_EYE_CORNERS = (33, 133)
RIGHT_EYE_CORNERS = (362, 263)

class HeadPoseEstimator:
    def pitch(self, frame, landmarks):
        le_mid_x = (landmarks[LEFT_EYE_CORNERS[0]][0] + landmarks[LEFT_EYE_CORNERS[1]][0]) / 2.0
        le_mid_y = (landmarks[LEFT_EYE_CORNERS[0]][1] + landmarks[LEFT_EYE_CORNERS[1]][1]) / 2.0
        re_mid_x = (landmarks[RIGHT_EYE_CORNERS[0]][0] + landmarks[RIGHT_EYE_CORNERS[1]][0]) / 2.0
        re_mid_y = (landmarks[RIGHT_EYE_CORNERS[0]][1] + landmarks[RIGHT_EYE_CORNERS[1]][1]) / 2.0
        eye_mid = ( (le_mid_x + re_mid_x)/2.0, (le_mid_y + re_mid_y)/2.0 )
        nose = landmarks[NOSE_TIP]
        ang = angle_deg(eye_mid, nose)
        # Convert to pitch-like angle: angle from vertical
        pitch = abs(90 - abs(ang))
        return pitch
