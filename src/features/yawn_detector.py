"""
Yawn detection using Mouth Aspect Ratio (MAR).
Detects yawning by measuring mouth opening.
"""

from src.utils.helpers import distance


class YawnDetector:
    """
    Detects yawning based on Mouth Aspect Ratio (MAR).
    
    MAR = (||p2-p8|| + ||p3-p7|| + ||p4-p6||) / (2 * ||p1-p5||)
    
    Where p1-p8 are mouth landmarks in order:
    - p1, p5: Left (61) and Right (291) corners
    - p2, p8: Upper Left (37) and Lower Left (84)
    - p3, p7: Upper Center (0) and Lower Center (17)
    - p4, p6: Upper Right (267) and Lower Right (314)
    """
    
    def __init__(self, mar_threshold=0.60, consec_frames=90, min_mouth_width=15,
                 max_yawns_per_minute=4,
                 min_inner_gap_px=15,
                 max_mar_variance=0.035,
                 hold_ratio=0.80,
                 max_width_change_ratio=0.70,
                 max_drop_frames=3):
        """
        Yawn detector tuned to require 3 continuous seconds of fully open mouth.
        
        Key parameters:
            mar_threshold:   0.60  — inner lip landmarks push MAR down; 0.60 is wide-open
            consec_frames:   90    — 3 seconds at 30fps (user requirement)
            min_inner_gap_px: 15px — absolute vertical gap between inner lips (p3↔p7)
                                     Closed mouth ≈ 2-5px, talking ≈ 5-12px, yawning ≥ 20px
        """
        self.mar_threshold = mar_threshold
        self.consec_frames = consec_frames
        self.min_mouth_width = min_mouth_width
        self.min_inner_gap_px = min_inner_gap_px
        self.max_mar_variance = max_mar_variance
        self.hold_ratio = hold_ratio
        self.max_width_change_ratio = max_width_change_ratio
        self.max_drop_frames = max(0, int(max_drop_frames))
        self.frame_counter = 0
        self._below_threshold_streak = 0
        self.total_yawns = 0
        self.is_yawning = False
        self.last_yawn_frame = 0
        self.yawn_cooldown = 60  # 2 seconds at 30 FPS - prevents ANY duplicate
        
        # Rate limiting (yawns per minute)
        self.max_yawns_per_minute = max_yawns_per_minute
        self.yawn_timestamps = []  # Track last 60 frames of yawn events
        self.rate_limit_window = 1800  # 60 seconds at 30 FPS (1800 frames)
        
        # Landmark consistency tracking
        self.prev_mar = 0.0
        self.mar_history = []
        # Only tracks above-threshold MAR values from the current active yawn window.
        # Kept separate from mar_history so _is_sustained_yawn() is never contaminated
        # by sub-threshold frames (e.g. drop frames tolerated by max_drop_frames).
        self.yawn_window_mar = []
        # Keep enough history to evaluate sustained yawn windows.
        self.max_history = max(10, self.consec_frames + 5)
        self.prev_mouth_width = 0
        
    def _validate_landmarks(self, mouth_points):
        """
        Validate mouth landmark quality before processing.
        
        Args:
            mouth_points: List of 8 mouth landmark points
            
        Returns:
            Boolean indicating if landmarks are valid
        """
        if not mouth_points or len(mouth_points) != 8:
            return False
        
        # Check all points are tuples with valid coordinates
        for point in mouth_points:
            if not isinstance(point, tuple) or len(point) < 2:
                return False
            x, y = point[0], point[1]
            # Check coordinates are reasonable (> 0, < 10000)
            if x <= 0 or y <= 0 or x > 10000 or y > 10000:
                return False
        
        # Check mouth is within reasonable vertical range
        # (mouth shouldn't be > 50% of frame height)
        vertical_dist = abs(mouth_points[7][1] - mouth_points[0][1])
        if vertical_dist > 300:  # Unrealistic mouth height
            return False
        
        return True
    
    def _check_landmark_stability(self, mouth_width):
        """
        Check if landmark width is stable (not jumping wildly).
        Prevents noise from being detected as yawning.
        
        Args:
            mouth_width: Current mouth width in pixels
            
        Returns:
            Boolean indicating if change is stable
        """
        if self.prev_mouth_width == 0:
            self.prev_mouth_width = mouth_width
            return True
        
        # Check for erratic jumps (more than 40% change in one frame = likely noise)
        percent_change = abs(mouth_width - self.prev_mouth_width) / (self.prev_mouth_width + 1)
        self.prev_mouth_width = mouth_width
        
        if percent_change > self.max_width_change_ratio:
            return False  # Too much change - likely tracking error
        
        return True
    
    def calculate_mar(self, mouth_points):
        """
        Calculate Mouth Aspect Ratio (MAR) with STRICT validation.
        
        p3 (landmark 13) = upper inner lip center
        p7 (landmark 14) = lower inner lip center
        B = distance(p3, p7) = the ACTUAL inner lip opening gap
        
        Closed mouth: B ≈ 2-5px  → returns 0.0
        Talking:      B ≈ 5-15px → returns 0.0 (below min_inner_gap_px)
        Yawning:      B ≈ 25-80px → proceeds to MAR calculation
        """
        # Step 1: Validate landmarks exist and are reasonable
        if not self._validate_landmarks(mouth_points):
            return 0.0
            
        p1, p2, p3, p4, p5, p6, p7, p8 = mouth_points
        
        # Step 2: Calculate distances
        A = distance(p2, p8)  # Outer vertical (upper-left ↔ lower-left)
        B = distance(p3, p7)  # INNER lip gap (landmark 13 ↔ 14) — THE KEY MEASURE
        C = distance(p4, p6)  # Outer vertical (upper-right ↔ lower-right)
        D = distance(p1, p5)  # Mouth width (left corner ↔ right corner)
        
        # Step 3: Check if any distance is invalid
        if D <= 0 or A < 0 or B < 0 or C < 0:
            return 0.0
        
        # Step 4: CRITICAL — Absolute inner lip gap check
        # Closed mouth: B is ~2-5px. Talking: ~5-15px. Yawning: 25-80px.
        # This single check stops nearly all false positives
        if B < self.min_inner_gap_px:
            return 0.0  # Mouth is not meaningfully open
        
        # Step 5: Validate mouth width is not too small (tracking noise)
        if D < self.min_mouth_width:
            return 0.0
        
        # Step 6: Check stability of mouth width (prevent erratic jumps)
        if not self._check_landmark_stability(D):
            return 0.0
            
        # Step 7: Calculate MAR formula
        mar = (A + B + C) / (2.0 * D)
        
        # Step 8: Reject unrealistic values
        if mar > 1.5 or mar < 0.0:
            return 0.0
        
        # Step 9: Check MAR doesn't jump too much frame-to-frame
        if self.prev_mar > 0:
            mar_change = abs(mar - self.prev_mar)
            if mar_change > 0.5:  # Too much change = tracking error
                return 0.0
        
        # Step 10: Track MAR history
        self.mar_history.append(mar)
        if len(self.mar_history) > self.max_history:
            self.mar_history.pop(0)
        
        self.prev_mar = mar
        return mar
    
    def _is_sustained_yawn(self):
        """
        Check if current yawn window shows sustained high opening (genuine yawn).
        Uses yawn_window_mar which only contains above-threshold values from the
        current active window, so sub-threshold drop frames cannot contaminate it.
        
        Key distinction from talking:
        - Talking: rapid ups/downs in MAR, HIGH variance
        - Yawning: mouth stays wide open, LOW variance
        
        Returns:
            Boolean indicating if this is a sustained yawn
        """
        if len(self.yawn_window_mar) < self.consec_frames:
            return False
        
        # Get last N above-threshold MAR values from active window
        recent_mar = self.yawn_window_mar[-self.consec_frames:]
        
        # Natural yawns can fluctuate a bit, so require a high ratio above threshold
        # instead of requiring every single frame to be above threshold.
        above_threshold = sum(1 for m in recent_mar if m > self.mar_threshold)
        if above_threshold < int(len(recent_mar) * 0.80):
            return False
        
        # Check sustained (values don't drop too much)
        high_frames = sum(1 for m in recent_mar if m > self.mar_threshold * 0.9)
        sustained = high_frames >= (len(recent_mar) * 0.7)
        
        if not sustained:
            return False
        
        # KEY: Variance check — talking has HIGH variance, yawning has LOW variance
        # Calculate variance of recent MAR values
        mean_mar = sum(recent_mar) / len(recent_mar)
        variance = sum((m - mean_mar) ** 2 for m in recent_mar) / len(recent_mar)
        
        # If variance is too high, the mouth is oscillating rapidly = talking, not yawning
        # Typical thresholds: yawning variance is lower than talking, but allow
        # moderate movement variation from real-time landmark jitter.
        if variance > self.max_mar_variance:
            return False  # Too much oscillation = talking pattern

        # Hold-phase validation: in the latest part of the window, mouth should
        # remain open and reasonably steady. This helps reject talking bursts.
        hold_window = max(8, int(self.consec_frames * 0.35))
        tail = recent_mar[-hold_window:]
        tail_above = sum(1 for m in tail if m > self.mar_threshold * 0.95)
        if tail_above < int(len(tail) * self.hold_ratio):
            return False

        tail_mean = sum(tail) / len(tail)
        tail_var = sum((m - tail_mean) ** 2 for m in tail) / len(tail)
        if tail_var > (self.max_mar_variance * 0.8):
            return False
        
        return True
    
    def _check_rate_limit(self, frame_count):
        """
        Check if yawn detection is within rate limit (max yawns per minute).
        
        Prevents unrealistic yawning patterns and reduces alert spam.
        
        Args:
            frame_count: Current frame number
            
        Returns:
            Boolean indicating if new yawn can be counted (respects rate limit)
        """
        # Clean up old timestamps outside the window
        cutoff_frame = frame_count - self.rate_limit_window
        self.yawn_timestamps = [f for f in self.yawn_timestamps if f > cutoff_frame]
        
        # Check if we're at the rate limit
        if len(self.yawn_timestamps) >= self.max_yawns_per_minute:
            return False  # Rate limit exceeded
        
        return True  # Can count this yawn
    
    def _record_yawn(self, frame_count):
        """
        Record a yawn event with timestamp for rate limiting.
        
        Args:
            frame_count: Current frame number when yawn is detected
        """
        self.yawn_timestamps.append(frame_count)
    
    def detect_yawn(self, mouth_points, frame_count=0):
        """
        Detect if person is yawning with STRICT multi-level validation.
        
        Args:
            mouth_points: List of mouth landmark points
            frame_count: Current frame number for cooldown tracking
            
        Returns:
            Tuple of (is_yawning, total_yawns, mar_value)
        """
        # Step 1: Get MAR (includes all validation checks)
        mar = self.calculate_mar(mouth_points)
        
        # Step 2: If MAR is invalid/too low, likely not yawning.
        # Allow a few drop frames to tolerate landmark jitter and avoid reset loops.
        if mar <= 0 or mar < self.mar_threshold:
            self._below_threshold_streak += 1
            if self._below_threshold_streak > self.max_drop_frames:
                if self.frame_counter > 0:
                    self.frame_counter = 0
                    self.yawn_window_mar = []  # Reset the clean window on genuine reset
                self._below_threshold_streak = 0
            self.is_yawning = False
            return False, self.total_yawns, mar

        self._below_threshold_streak = 0
        
        # Step 3: MAR is high - accumulate into the clean yawn window and count frames
        self.yawn_window_mar.append(mar)
        # Bound the window to avoid unbounded growth during very long yawns
        if len(self.yawn_window_mar) > self.consec_frames + 10:
            self.yawn_window_mar = self.yawn_window_mar[-(self.consec_frames + 10):]
        self.frame_counter += 1
        
        # Step 4: Check if we have enough consecutive high frames
        if self.frame_counter >= self.consec_frames:
            # Step 5: Verify this is a sustained yawn (not just a spike)
            if self._is_sustained_yawn():
                # Step 6: Check cooldown to prevent duplicates
                if not self.is_yawning:
                    # Not currently yawning AND enough time has passed since last yawn
                    if self.last_yawn_frame == 0 or (frame_count - self.last_yawn_frame) > self.yawn_cooldown:
                        # Step 7: Check rate limit (realistic yawn frequency)
                        if self._check_rate_limit(frame_count):
                            self.is_yawning = True
                            self.total_yawns += 1
                            self.last_yawn_frame = frame_count
                            self._record_yawn(frame_count)  # Record for rate limiting
                        # else: Rate limit exceeded, don't count
                    # else: In cooldown period, don't count
                else:
                    # Already yawning, stay in state
                    self.is_yawning = True
            else:
                # High MAR but not sustained = noise/tracking error
                self.frame_counter = 0
                self.is_yawning = False
        
        return self.is_yawning, self.total_yawns, mar
    
    def reset(self):
        """Reset yawn counter and state."""
        self.frame_counter = 0
        self._below_threshold_streak = 0
        self.total_yawns = 0
        self.is_yawning = False
        self.last_yawn_frame = 0
        self.yawn_timestamps = []
        self.prev_mar = 0.0
        self.mar_history = []
        self.yawn_window_mar = []
        self.prev_mouth_width = 0

    def reset_transient_state(self):
        """Clear in-progress yawn window state while preserving total counters."""
        self.frame_counter = 0
        self._below_threshold_streak = 0
        self.is_yawning = False
        self.prev_mar = 0.0
        self.mar_history = []
        self.yawn_window_mar = []
        self.prev_mouth_width = 0
