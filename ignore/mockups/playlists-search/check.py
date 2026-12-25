"""Drive the search mockup in one color scheme and print what each step shows."""

import contextlib
import sys
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

scheme = sys.argv[1]
full = scheme == "light"
R = Path("ignore/mockups/playlists-search/shots")
R.mkdir(parents=True, exist_ok=True)
BOX = "#playlists-overview-quick-filter"
errors = []


def say(*a):
    """Print one line, led by the color scheme."""
    print(scheme, *a, flush=True)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    c = b.new_context(viewport={"width": 2560, "height": 1300}, device_scale_factor=1.5)
    c.add_init_script(f"localStorage.setItem('mantine-color-scheme-value','{scheme}')")
    g = c.new_page()
    g.set_default_timeout(15000)
    g.on("pageerror", lambda e: errors.append(str(e)))
    g.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

    def rows():
        """Count the rows the table shows."""
        return g.evaluate(
            """async () => {
              const grid = 'playlists-overview-grid';
              const api = await window.dash_ag_grid.getApiAsync(grid);
              return api.getDisplayedRowCount();
            }"""
        )

    def options():
        """List the open list's group names and options, in order."""
        return g.evaluate(
            """() => {
              const option = '[data-combobox-option]';
              const group = '.mantine-Autocomplete-groupLabel';
              const parts = (e) => [...e.querySelectorAll('.mock-option > span')];
              return [...document.querySelectorAll(`${group}, ${option}`)]
                .filter((e) => e.offsetHeight)
                .map((e) => e.matches(option)
                  ? '   ' + parts(e).map((s) => s.textContent).join('  |  ')
                  : e.textContent);
            }"""
        )

    def opened():
        """Load the page and wait for its rows."""
        g.goto("http://127.0.0.1:8067/playlists")
        g.wait_for_selector(BOX)
        g.wait_for_function(
            "() => document.querySelectorAll('.playlist-overview-grid .ag-row').length > 5"
        )
        g.wait_for_timeout(700)

    def shot(name, clip=None):
        """Save a screenshot of the page, or of one part of it."""
        g.screenshot(
            path=str(R / f"{scheme}-{name}.png"), **({"clip": clip} if clip else {})
        )

    near = {"x": 225, "y": 65, "width": 760, "height": 560}
    opened()
    say("rows at rest", rows(), "| menu open", bool(options()))
    shot("rest")
    for q in (
        ["Controlsph", "Controlsphere", "voltaic", "KovaaKsPeekingEggplantBfg", "zzqq"]
        if full
        else ["Controlsph", "zzqq", "Controlsphere", "voltaic"]
    ):
        g.fill(BOX, "")
        g.click(BOX)
        g.keyboard.type(q)
        g.wait_for_timeout(450)
        say(f"typed {q!r}: table rows", rows())
        [say("  ", o) for o in options()]
        say(
            "   table says:",
            g.evaluate(
                """() => [
                  ...document.querySelectorAll('.playlist-overview-grid .ag-overlay')
                ].map((e) => e.innerText.trim()).join('')"""
            ),
            "| readout:",
            g.text_content("#mock-readout"),
        )
        shot(f"typed-{q[:8]}", near)
    g.fill(BOX, "")
    g.click(BOX)
    g.keyboard.type("Controlsphere")
    g.wait_for_timeout(400)
    g.locator("[data-combobox-option]:visible", has_text="Controlsphere").first.click()
    g.wait_for_timeout(900)
    say(
        "picked scenario: box",
        g.input_value(BOX),
        "| rows",
        rows(),
        "|",
        g.text_content("#mock-readout"),
        "| menu open",
        bool(options()),
    )
    shot("picked")
    if full:
        g.click(BOX)
        g.keyboard.press("End")
        g.keyboard.type("x")
        g.wait_for_timeout(500)
        say(
            "edited after pick: rows",
            rows(),
            "| readout",
            repr(g.text_content("#mock-readout")),
        )
        g.fill(BOX, "")
        g.wait_for_timeout(500)
        say("cleared: rows", rows())
        g.click(BOX)
        g.keyboard.type("dotts intermediate")
        g.wait_for_timeout(400)
        g.keyboard.press("ArrowDown")
        g.keyboard.press("Enter")
        g.wait_for_timeout(700)
        say(
            "keyboard pick: box",
            g.input_value(BOX),
            "| rows",
            rows(),
            "|",
            g.text_content("#mock-readout"),
        )
        g.fill(BOX, "voltaic")
        g.wait_for_timeout(400)
        g.keyboard.press("Escape")
        g.locator("h2").first.click()
        g.wait_for_timeout(300)
        say("Escape then blur keeps text:", g.input_value(BOX), "| rows", rows())
        g.fill(BOX, "")
        g.click(BOX)
        g.keyboard.type("KovaaKsPeekingEggplantBfg")
        g.wait_for_timeout(400)
        g.locator("[data-combobox-option]:visible").first.click()
        g.wait_for_url("**/playlists/KovaaKsPeekingEggplantBfg")
        say("picked by code ->", g.url)
        opened()
        g.click(".mock-try >> nth=2")
        g.wait_for_timeout(500)
        say("sample button: box", g.input_value(BOX), "| options", len(options()))
    say("errors", sorted(set(errors))[:6])
    with contextlib.suppress(Error):
        b.close()
