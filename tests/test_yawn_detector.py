from src.features.yawn_detector import YawnDetector


def _mouth_points(y_gap=40, width=120):
    # 8 points matching YawnDetector's MAR mapping.
    # p1, p5 are corners; p3, p7 are inner lip center points.
    left_x = 100
    right_x = left_x + width
    center_x = (left_x + right_x) // 2

    p1 = (left_x, 200)
    p2 = (left_x + 15, 185)
    p3 = (center_x, 180)
    p4 = (right_x - 15, 185)
    p5 = (right_x, 200)
    p6 = (right_x - 15, 185 + y_gap)
    p7 = (center_x, 180 + y_gap)
    p8 = (left_x + 15, 185 + y_gap)
    return [p1, p2, p3, p4, p5, p6, p7, p8]


def test_sustained_yawn_increments_counter_when_frames_met():
    detector = YawnDetector(
        mar_threshold=0.30,
        consec_frames=12,
        min_mouth_width=20,
        max_yawns_per_minute=10,
        min_inner_gap_px=10,
    )

    points = _mouth_points(y_gap=40, width=120)

    is_yawning, yawn_count, _ = False, 0, 0.0
    for frame in range(1, 20):
        is_yawning, yawn_count, _ = detector.detect_yawn(points, frame_count=frame)

    assert is_yawning is True
    assert yawn_count == 1


def test_non_yawn_mouth_opening_does_not_increment_counter():
    detector = YawnDetector(
        mar_threshold=0.50,
        consec_frames=8,
        min_mouth_width=20,
        max_yawns_per_minute=10,
        min_inner_gap_px=20,
    )

    # Inner gap too small for yawning.
    points = _mouth_points(y_gap=8, width=120)

    for frame in range(1, 20):
        is_yawning, yawn_count, _ = detector.detect_yawn(points, frame_count=frame)

    assert is_yawning is False
    assert yawn_count == 0
