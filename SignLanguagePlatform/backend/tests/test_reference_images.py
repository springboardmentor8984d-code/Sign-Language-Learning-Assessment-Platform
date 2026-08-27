from app.services.course.asl_handshapes import ASL_HANDSHAPES, get_description
from app.services.course.reference_image_generator import generate_reference_svg


def test_all_26_letters_have_handshape_data():
    alphabet = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    for letter in alphabet:
        assert letter in ASL_HANDSHAPES, f"Missing handshape data for {letter}"


def test_all_26_letters_generate_valid_svg():
    alphabet = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    for letter in alphabet:
        svg = generate_reference_svg(letter)
        assert svg.startswith("<svg")
        assert svg.strip().endswith("</svg>")
        assert letter in svg


def test_motion_letters_get_motion_badge():
    assert "MOTION" in generate_reference_svg("J")
    assert "MOTION" in generate_reference_svg("Z")


def test_non_motion_letter_has_no_motion_badge():
    assert "MOTION" not in generate_reference_svg("A")


def test_unknown_label_falls_back_to_generic_card():
    svg = generate_reference_svg("space")
    assert svg.startswith("<svg")
    assert "SPACE" in svg.upper()


def test_descriptions_exist_for_all_letters():
    alphabet = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    for letter in alphabet:
        desc = get_description(letter)
        assert isinstance(desc, str) and len(desc) > 5
