"""
Mouth landmark extraction from MediaPipe face mesh.
"""

# MediaPipe face mesh mouth landmark indices
# Inner lips (top to bottom, left to right)
MOUTH_INNER_TOP = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308]
MOUTH_INNER_BOTTOM = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308]

# Outer lips
MOUTH_OUTER_TOP = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291]
MOUTH_OUTER_BOTTOM = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291]

# Key mouth points for MAR calculation (8-point)
# p1 = left corner (61),  p5 = right corner (291)  → width baseline
# For vertical: use INNER LIP midpoints (13=upper inner, 14=lower inner)
# These two are nearly touching when mouth is closed (2-5px apart)
# and wide open during a real yawn (30-80px apart)
MOUTH_LANDMARKS = [
    61,   # p1: Left corner
    37,   # p2: Upper left outer
    13,   # p3: Upper inner center  ← key change: inner lip
    267,  # p4: Upper right outer
    291,  # p5: Right corner
    314,  # p6: Lower right outer
    14,   # p7: Lower inner center  ← key change: inner lip
    84    # p8: Lower left outer
]


class MouthDetector:
    """Extract mouth landmarks for yawn detection."""
    
    def __init__(self):
        # Use key points around the mouth for MAR calculation
        self.mouth_indices = MOUTH_LANDMARKS
    
    def get_mouth_points(self, landmarks):
        """
        Extract mouth landmark points from full face landmarks.
        
        Args:
            landmarks: List of all 468 face landmarks from MediaPipe (as pixel coordinates from FaceDetector)
            
        Returns:
            List of 8 mouth points as (x, y) tuples for MAR calculation
        """
        if not landmarks or len(landmarks) < 468:
            return []
        
        mouth_points = []
        for idx in self.mouth_indices:
            if idx < len(landmarks):
                lm = landmarks[idx]
                # Landmarks from FaceDetector are already pixel coordinates as tuples
                if isinstance(lm, tuple) and len(lm) >= 2:
                    mouth_points.append(lm)
                else:
                    return []  # Invalid landmark format
        
        return mouth_points if len(mouth_points) == 8 else []
    
    def visualize_mouth(self, frame, landmarks):
        """
        Draw mouth landmarks on frame for debugging.
        
        Args:
            frame: OpenCV image
            landmarks: List of mouth landmark points
            
        Returns:
            Frame with mouth landmarks drawn
        """
        import cv2
        
        if not landmarks or len(landmarks) < 8:
            return frame
        
        # Draw mouth points
        for i, point in enumerate(landmarks):
            cv2.circle(frame, point, 2, (0, 255, 0), -1)
            cv2.putText(frame, str(i), (point[0]+5, point[1]), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
        
        # Draw lines connecting mouth points
        for i in range(len(landmarks)-1):
            cv2.line(frame, landmarks[i], landmarks[i+1], (0, 255, 0), 1)
        
        return frame
