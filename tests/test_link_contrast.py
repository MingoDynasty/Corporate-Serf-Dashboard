"""Keep shared text links readable on the page and the two notice tints.

The tints are Mantine's own formula, copied here because nothing in Python
exposes it, so a green run says nothing about a new Mantine. Read from the
bundle of dash-mantine-components 3.0.0, and the same in 3.1.0 (the ``-light``
variables): shade 1 in light mode, and in dark shade 9 with each channel halved,
then rounded half up to a whole byte. The rounding decides a near miss: blue 3 on
the dark yellow is 4.4997:1 with it and 4.5195:1 without. Mantine 8 drew the tints
translucent, and this test went on passing with that formula after the move to 9
took the yellow notice's link in dark mode under 4.5:1.
"""

import re
from pathlib import Path

import dash_mantine_components as dmc
import pytest

from source import app_shell

STYLESHEET = Path(__file__).resolve().parents[1] / "assets" / "stylesheet.css"


def _rgb(hex_color):
    value = hex_color.lstrip("#")
    if len(value) == 3:
        value = "".join(character * 2 for character in value)
    return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))


def _luminance(rgb):
    linear = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in (byte / 255 for byte in rgb)
    ]
    return sum(
        channel * weight for channel, weight in zip(linear, (0.2126, 0.7152, 0.0722))
    )


def _anchor_override(selector):
    css = STYLESHEET.read_text(encoding="utf-8")
    rule = re.search(rf"^{re.escape(selector)} \{{([^}}]*)\}}", css, re.MULTILINE)
    override = re.search(
        r"--mantine-color-anchor:\s*var\(--mantine-color-(\w+)-(\d)\)",
        rule[1] if rule else "",
    )
    return override.groups() if override else None


def _anchor_color(scheme, surface):
    root = _anchor_override(f':root:root[data-mantine-color-scheme="{scheme}"]')
    panel = surface == "yellow" and _anchor_override(
        f'[data-mantine-color-scheme="{scheme}"] .alert-panel-caution'
    )
    # Mantine's default anchor shades are blue 6 in light and blue 4 in dark.
    color, shade = panel or root or ("blue", 6 if scheme == "light" else 4)
    return _rgb(dmc.DEFAULT_THEME["colors"][color][int(shade)])


def _surface_color(scheme, surface):
    theme = dmc.DEFAULT_THEME
    if surface == "page":
        return _rgb(theme["white"] if scheme == "light" else theme["colors"]["dark"][7])
    if scheme == "light":
        return _rgb(theme["colors"][surface][1])
    return tuple((byte + 1) // 2 for byte in _rgb(theme["colors"][surface][9]))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("surface", ["page", "blue", "yellow"])
def test_shared_text_links_clear_normal_text_contrast(scheme, surface):
    luminances = sorted(
        (
            _luminance(_anchor_color(scheme, surface)),
            _luminance(_surface_color(scheme, surface)),
        )
    )
    contrast = (luminances[1] + 0.05) / (luminances[0] + 0.05)
    assert contrast >= 4.5, f"{scheme} {surface}: {contrast:.4f}:1"


def test_text_links_have_a_persistent_visual_cue():
    provider = app_shell.layout()
    assert (
        provider.theme["components"]["Anchor"]["defaultProps"]["underline"] == "always"
    )
