"""Read why a playlist table is empty, on screen and as a screen reader hears it.

Install the screenshots dependency group to run these browser regressions.
They take the browser channel the linked-hover regressions take, from
``CSD_HOVER_BROWSER``.
"""

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pytest

playwright = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]
REASON = ".ag-overlay-no-rows-wrapper"
ANNOUNCED = ".ag-aria-description-container"
ALL_HIDDEN = "All playlists are hidden. Turn on the Show hidden switch to manage them."


@pytest.fixture(scope="module")
def tables_origin(tmp_path_factory):
    """Serve the app with every playlist hidden and no username."""
    state = tmp_path_factory.mktemp("tables-app")
    stats = state / "stats"
    stats.mkdir()
    (state / "data").mkdir()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    (state / "config.toml").write_text(
        f'host = "127.0.0.1"\nport = {port}\ndebug = false\n'
        "percentile_warmup_enabled = false\n",
        encoding="utf-8",
    )
    (state / "data" / "settings.json").write_text(
        json.dumps({"schema_version": 1, "stats_dir": str(stats)}),
        encoding="utf-8",
    )
    (state / "data" / "playlist_visibility.json").write_text(
        json.dumps({"schema_version": 1, "shown_playlists": []}),
        encoding="utf-8",
    )
    origin = f"http://127.0.0.1:{port}"
    with (state / "server.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [sys.executable, "source/app.py"],
            cwd=ROOT,
            env={**os.environ, "CSD_STATE_DIR": str(state)},
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    pytest.fail((state / "server.log").read_text(encoding="utf-8"))
                try:
                    with urlopen(origin + "/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except URLError, TimeoutError:
                    time.sleep(0.1)
            else:
                pytest.fail("The isolated app did not start.")
            yield origin
        finally:
            process.terminate()
            process.wait(timeout=15)


@pytest.fixture
def tables_page(tables_origin):
    with playwright.sync_playwright() as runtime:
        channel = os.environ.get("CSD_HOVER_BROWSER")
        browser = (
            runtime.firefox.launch()
            if channel == "firefox"
            else runtime.chromium.launch(channel=channel)
        )
        context = browser.new_context()
        context.route(
            "**/*",
            lambda route: (
                route.continue_()
                if route.request.url.startswith(tables_origin + "/")
                else route.abort()
            ),
        )
        yield context.new_page()
        browser.close()


def _expect(page, selector, text):
    playwright.expect(page.locator(selector)).to_have_text(text, timeout=15_000)


def test_the_reason_replaces_the_loading_announcement(tables_page, tables_origin):
    page = tables_page
    held = []

    def hold_the_rows(route):
        if "playlist-scenarios-grid.rowData" in (route.request.post_data or ""):
            held.append(route)
        else:
            route.fallback()

    page.route("**/_dash-update-component*", hold_the_rows)
    page.goto(f"{tables_origin}/playlists/NotACode")
    _expect(page, ANNOUNCED, "Loading...")
    playwright.expect(page.locator(REASON)).to_have_count(0)

    held.pop().fallback()

    _expect(page, REASON, "No imported playlist has the code NotACode.")
    _expect(page, ANNOUNCED, "No imported playlist has the code NotACode.")


def test_the_reason_replaces_the_filter_announcement(tables_page, tables_origin):
    page = tables_page
    page.goto(f"{tables_origin}/playlists")
    _expect(page, REASON, ALL_HIDDEN)
    _expect(page, f"{REASON} b", "Show hidden")
    _expect(page, ANNOUNCED, ALL_HIDDEN)

    show_hidden = page.locator("#playlists-overview-show-hidden")
    show_hidden.evaluate("element => element.click()")
    page.locator("#playlists-overview-grid .ag-row").first.wait_for()
    _expect(page, ANNOUNCED, "")
    page.locator("#playlists-overview-quick-filter").fill("no such playlist")
    _expect(page, ANNOUNCED, "No playlists match the filter.")

    show_hidden.evaluate("element => element.click()")

    _expect(page, REASON, ALL_HIDDEN)
    _expect(page, ANNOUNCED, ALL_HIDDEN)
