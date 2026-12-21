import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]


def test_shared_navigation_background_is_green():
    css = (SRC / "static/css/style.css").read_text(encoding="utf-8")
    background = re.search(r"\.navbar-modern\s*\{\s*background:\s*([^;]+);", css)
    assert background is not None, "Missing shared navigation background"

    colors = re.findall(r"#([0-9a-fA-F]{6})\b", background[1])
    assert len(colors) == 2, f"Expected two green gradient stops, got {background[1]}"
    for color in colors:
        red, green, blue = bytes.fromhex(color)
        assert green > max(red, blue), f"#{color} is not green"
