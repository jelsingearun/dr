from src.features.blink_detector import BlinkDetector


def test_blink_count_requires_valid_closed_to_open_sequence():
    detector = BlinkDetector(min_frames=2)

    # Stable open-eye frames should not increment blink count.
    for _ in range(20):
        detector.update(False, valid=True)

    assert detector.blink_count == 0


def test_invalid_eye_frames_do_not_create_blinks():
    detector = BlinkDetector(min_frames=2)

    # Invalid EAR/landmark frames must not affect blink count.
    for _ in range(30):
        detector.update(False, valid=False)

    assert detector.blink_count == 0


def test_valid_blink_is_counted_once_after_reopen():
    detector = BlinkDetector(min_frames=2)

    detector.update(True, valid=True)
    detector.update(True, valid=True)
    detector.update(False, valid=True)

    assert detector.blink_count == 1
