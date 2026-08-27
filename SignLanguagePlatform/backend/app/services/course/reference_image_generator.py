"""
Generates a clean, consistent, license-free SVG reference-image "card" for
each ASL letter, driven entirely by the canonical handshape data in
`asl_handshapes.py`.

Why SVG + generated, instead of dataset photos:
  - No licensing ambiguity (nothing scraped, nothing from a third-party
    dataset with unclear reuse terms).
  - Perfectly consistent visual style across all 26 letters (same palette,
    same layout, same proportions) -- professional/educational look.
  - Directly reflects the same finger-state data the Feedback Engine uses,
    so the reference image and the corrective feedback can never disagree
    with each other.
  - Crisp at any size (vector), tiny file size, no image-hosting/CDN needed.

This is a schematic hand-shape DIAGRAM (which fingers are up/down, plus a
short caption), not a photorealistic hand illustration -- an intentional
trade-off given the "no scraped/unlicensed assets" constraint. It is used
purely for learner visual guidance and is NEVER read by the ML pipeline.
"""

from __future__ import annotations

from app.services.course.asl_handshapes import ASL_HANDSHAPES, HandshapeSpec, get_description

_FINGER_ORDER = ["thumb", "index", "middle", "ring", "pinky"]
_FINGER_LABELS = {"thumb": "Thumb", "index": "Index", "middle": "Middle", "ring": "Ring", "pinky": "Pinky"}

_ACCENT = "#4f46e5"
_ACCENT_LIGHT = "#eef2ff"
_EXTENDED_COLOR = "#4f46e5"
_CURLED_COLOR = "#c7d2fe"
_TEXT_DARK = "#1e293b"
_TEXT_MUTED = "#64748b"

_CARD_W = 320
_CARD_H = 380


def generate_reference_svg(label: str) -> str:
    """Returns a complete, self-contained SVG document (string) for `label`."""
    letter = label.upper()
    spec = ASL_HANDSHAPES.get(letter)

    if spec is None:
        return _generate_generic_card(letter)

    return _generate_handshape_card(letter, spec)


def _generate_handshape_card(letter: str, spec: HandshapeSpec) -> str:
    orientation_badge = {
        "up": "",
        "side": '<text x="160" y="26" font-size="11" fill="#94a3b8" text-anchor="middle" font-family="Arial, sans-serif">(sideways orientation)</text>',
        "down": '<text x="160" y="26" font-size="11" fill="#94a3b8" text-anchor="middle" font-family="Arial, sans-serif">(pointed downward)</text>',
    }.get(spec.orientation, "")

    motion_badge = ""
    if spec.has_motion:
        motion_badge = (
            '<g transform="translate(230,60)">'
            '<path d="M0,10 Q10,0 20,10 T40,10" stroke="#f59e0b" stroke-width="2.5" fill="none" '
            'stroke-linecap="round"/>'
            '<text x="20" y="26" font-size="9" fill="#f59e0b" text-anchor="middle" '
            'font-family="Arial, sans-serif" font-weight="bold">MOTION</text>'
            "</g>"
        )

    bars = []
    bar_width = 40
    gap = 12
    total_width = bar_width * 5 + gap * 4
    start_x = (_CARD_W - total_width) / 2
    baseline_y = 300

    for i, finger in enumerate(_FINGER_ORDER):
        state = spec.fingers.get(finger, "curled")
        is_extended = state == "extended"
        bar_h = 110 if is_extended else 40
        bar_x = start_x + i * (bar_width + gap)
        bar_y = baseline_y - bar_h
        fill = _EXTENDED_COLOR if is_extended else _CURLED_COLOR
        bars.append(
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_width}" height="{bar_h}" '
            f'rx="10" fill="{fill}" />'
        )
        bars.append(
            f'<text x="{bar_x + bar_width / 2:.1f}" y="{baseline_y + 18}" font-size="10" '
            f'fill="{_TEXT_MUTED}" text-anchor="middle" font-family="Arial, sans-serif">'
            f'{_FINGER_LABELS[finger]}</text>'
        )
        state_label = "UP" if is_extended else "curled"
        state_color = _EXTENDED_COLOR if is_extended else "#94a3b8"
        bars.append(
            f'<text x="{bar_x + bar_width / 2:.1f}" y="{bar_y - 6:.1f}" font-size="9" '
            f'fill="{state_color}" text-anchor="middle" font-family="Arial, sans-serif" '
            f'font-weight="bold">{state_label}</text>'
        )

    shape_note_svg = ""
    if spec.shape_note:
        shape_note_svg = _wrap_text_svg(spec.shape_note, x=160, y=340, max_chars=42, color=_TEXT_MUTED)

    return f"""<svg width="{_CARD_W}" height="{_CARD_H}" viewBox="0 0 {_CARD_W} {_CARD_H}" \
xmlns="http://www.w3.org/2000/svg">
  <rect x="0" y="0" width="{_CARD_W}" height="{_CARD_H}" rx="20" fill="#ffffff" stroke="#e2e8f0" stroke-width="2"/>
  <rect x="0" y="0" width="{_CARD_W}" height="70" rx="20" fill="{_ACCENT_LIGHT}"/>
  <rect x="0" y="50" width="{_CARD_W}" height="20" fill="{_ACCENT_LIGHT}"/>
  <text x="160" y="46" font-size="34" font-weight="900" fill="{_ACCENT}" text-anchor="middle" \
font-family="Arial, sans-serif">Letter {letter}</text>
  {orientation_badge}
  {motion_badge}
  <text x="160" y="95" font-size="11" fill="{_TEXT_MUTED}" text-anchor="middle" \
font-family="Arial, sans-serif" letter-spacing="1">ASL FINGERSPELLING HANDSHAPE</text>
  <line x1="20" y1="110" x2="300" y2="110" stroke="#e2e8f0" stroke-width="1"/>
  {"".join(bars)}
  <text x="160" y="122" font-size="10" fill="#94a3b8" text-anchor="middle" \
font-family="Arial, sans-serif">Which fingers are extended vs. curled</text>
  {shape_note_svg}
</svg>"""


def _generate_generic_card(letter: str) -> str:
    description = get_description(letter)
    desc_svg = _wrap_text_svg(description, x=160, y=190, max_chars=32, color=_TEXT_MUTED)
    return f"""<svg width="{_CARD_W}" height="{_CARD_H}" viewBox="0 0 {_CARD_W} {_CARD_H}" \
xmlns="http://www.w3.org/2000/svg">
  <rect x="0" y="0" width="{_CARD_W}" height="{_CARD_H}" rx="20" fill="#ffffff" stroke="#e2e8f0" stroke-width="2"/>
  <rect x="0" y="0" width="{_CARD_W}" height="70" rx="20" fill="{_ACCENT_LIGHT}"/>
  <rect x="0" y="50" width="{_CARD_W}" height="20" fill="{_ACCENT_LIGHT}"/>
  <text x="160" y="46" font-size="30" font-weight="900" fill="{_ACCENT}" text-anchor="middle" \
font-family="Arial, sans-serif">{letter}</text>
  {desc_svg}
</svg>"""


def _wrap_text_svg(text: str, x: int, y: int, max_chars: int, color: str, line_height: int = 18) -> str:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)

    tspans = "".join(
        f'<tspan x="{x}" dy="{0 if i == 0 else line_height}">{_escape_xml(line)}</tspan>'
        for i, line in enumerate(lines)
    )
    return (
        f'<text x="{x}" y="{y}" font-size="12" fill="{color}" text-anchor="middle" '
        f'font-family="Arial, sans-serif">{tspans}</text>'
    )


def _escape_xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )
