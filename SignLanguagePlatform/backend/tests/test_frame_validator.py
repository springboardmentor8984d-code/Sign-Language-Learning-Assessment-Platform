from app.services.realtime.frame_validator import FrameValidationInput, FrameValidator


def _complete_hand(cx=0.5, cy=0.5):
    # 21 points clustered around (cx, cy), all inside [0,1]
    return [(cx + (i % 5) * 0.01, cy + (i % 7) * 0.01, 0.0) for i in range(21)]


def test_no_person_detected():
    validator = FrameValidator()
    result = validator.validate(FrameValidationInput(num_people_detected=0, hand_landmarks=None))
    assert result.valid is False
    assert result.person_detected is False
    assert result.reason == "NO_PERSON"


def test_multiple_people():
    validator = FrameValidator()
    result = validator.validate(
        FrameValidationInput(num_people_detected=2, hand_landmarks=_complete_hand(), num_hands_detected=1)
    )
    assert result.valid is False
    assert result.multiple_people is True
    assert result.reason == "MULTIPLE_PEOPLE"


def test_no_hand_detected():
    validator = FrameValidator()
    result = validator.validate(
        FrameValidationInput(num_people_detected=1, hand_landmarks=None, num_hands_detected=0)
    )
    assert result.valid is False
    assert result.hand_detected is False
    assert result.reason == "NO_HAND"


def test_partial_hand():
    validator = FrameValidator()
    hand = _complete_hand()
    # Corrupt some landmarks to be out of the normalized [0,1] range.
    hand[0] = (1.5, 1.5, 0.0)
    hand[1] = (-0.2, 0.4, 0.0)
    result = validator.validate(
        FrameValidationInput(num_people_detected=1, hand_landmarks=hand, num_hands_detected=1)
    )
    assert result.hand_detected is True
    assert result.hand_complete is False
    assert result.reason == "PARTIAL_HAND"


def test_valid_complete_centered_hand():
    validator = FrameValidator()
    result = validator.validate(
        FrameValidationInput(
            num_people_detected=1, hand_landmarks=_complete_hand(0.5, 0.5), num_hands_detected=1
        )
    )
    assert result.valid is True
    assert result.hand_detected is True
    assert result.hand_complete is True
    assert result.hand_centered is True
    assert result.reason is None


def test_hand_off_center():
    validator = FrameValidator()
    result = validator.validate(
        FrameValidationInput(
            num_people_detected=1, hand_landmarks=_complete_hand(0.02, 0.02), num_hands_detected=1
        )
    )
    assert result.hand_complete is True
    assert result.hand_centered is False
    assert result.reason == "HAND_OFF_CENTER"


def test_body_not_visible_when_pose_present_but_low_visibility():
    validator = FrameValidator()
    result = validator.validate(
        FrameValidationInput(
            num_people_detected=1,
            hand_landmarks=_complete_hand(),
            num_hands_detected=1,
            pose_landmarks=[(0.0, 0.0, 0.0)] * 33,
            pose_visibility_scores=[0.1] * 33,
        )
    )
    assert result.body_visible is False
    assert result.reason == "BODY_NOT_VISIBLE"


def test_no_pose_model_run_does_not_fail_body_check():
    validator = FrameValidator()
    result = validator.validate(
        FrameValidationInput(
            num_people_detected=1,
            hand_landmarks=_complete_hand(),
            num_hands_detected=1,
            pose_landmarks=None,
        )
    )
    assert result.body_visible is True
    assert result.valid is True
