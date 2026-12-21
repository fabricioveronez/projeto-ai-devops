import re
from pathlib import Path

import pytest

CSS = (Path(__file__).resolve().parents[1] / "static/css/style.css").read_text(
    encoding="utf-8"
)


@pytest.mark.parametrize("selector", ["body", ".main-container", ".navbar-modern"])
def test_shared_page_surfaces_have_a_solid_blue_background(selector):
    rule = re.search(rf"^{re.escape(selector)}\s*\{{([^}}]+)\}}", CSS, re.MULTILINE)
    assert rule is not None
    background = re.search(r"\bbackground(?:-color)?:\s*([^;]+);", rule[1])
    assert background is not None

    color = re.fullmatch(r"#([0-9a-fA-F]{6})", background[1].strip())
    assert color is not None, f"Expected a solid color, got {background[1]}"
    red, green, blue = bytes.fromhex(color[1])
    assert blue > max(red, green), f"{background[1]} is not blue"
