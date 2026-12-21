import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]


def test_shared_navigation_background_is_solid_blue():
    css = (SRC / "static/css/style.css").read_text(encoding="utf-8")
    background = re.search(r"\.navbar-modern\s*\{\s*background:\s*([^;]+);", css)
    assert background is not None, "Missing shared navigation background"
    color = re.fullmatch(r"#([0-9a-fA-F]{6})", background[1].strip())
    assert color is not None, f"Expected a solid color, got {background[1]}"
    red, green, blue = bytes.fromhex(color[1])
    assert blue > max(red, green), f"{color[0]} is not blue"


def test_page_backgrounds_are_blue_in_both_color_schemes():
    css = (SRC / "static/css/style.css").read_text(encoding="utf-8")
    for selector, token in (("body", "page-background"), (".main-container", "content-background")):
        rule = re.search(rf"^{re.escape(selector)}\s*\{{([^}}]+)\}}", css, re.MULTILINE)
        assert rule is not None
        assert f"background-color: var(--{token});" in rule[1]

        light, dark = css.split("@media (prefers-color-scheme: dark)", 1)
        for scheme in (light, dark):
            color = re.search(rf"--{token}:\s*#([0-9a-fA-F]{{6}});", scheme)
            assert color is not None, f"Missing color for {token}"
            red, green, blue = bytes.fromhex(color[1])
            assert blue > max(red, green), f"#{color[1]} is not blue"
