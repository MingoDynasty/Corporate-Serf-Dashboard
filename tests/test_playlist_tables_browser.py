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
# The grid's own live region, and the app's beside each table.
GRID_SAYS = ".ag-aria-description-container"
OVERVIEW_SAYS = "#playlists-overview-grid-empty-reason"
SCENARIOS_SAY = "#playlist-scenarios-grid-empty-reason"
FILTER = "#playlists-overview-quick-filter"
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


def _hold_the_grids_announcements(page):
    """Hold each grid announcement for 2 seconds, and record what it writes.

    AG Grid queues an announcement for 200 ms. At that length, whether one is
    still queued when a table empties depends on how fast the machine is. The
    observer is older than the app's, so it reads each text before the app can
    change it.
    """
    page.add_init_script(
        """
        const realSetTimeout = window.setTimeout;
        window.setTimeout = (callback, delay, ...rest) =>
            realSetTimeout(callback, delay === 200 ? 2000 : delay, ...rest);
        window.writtenUnderReason = [];
        new MutationObserver((records) => {
            for (const {target} of records) {
                if (
                    target.matches?.("GRID_SAYS") &&
                    document.querySelector("REASON")
                ) {
                    window.writtenUnderReason.push(target.textContent);
                }
            }
        }).observe(document, {childList: true, subtree: true});
        """.replace("GRID_SAYS", GRID_SAYS).replace("REASON", REASON)
    )


def _hold_the_rows(page, grid_id):
    """Collect the requests for a table's rows, unanswered."""
    held = []

    def hold(route):
        if f"{grid_id}.rowData" in (route.request.post_data or ""):
            held.append(route)
        else:
            route.fallback()

    page.route("**/_dash-update-component*", hold)
    return held


def _grid_says_over_time(page, milliseconds=700):
    """Return every text the grid's live region holds in a drawn frame.

    The grid writes about 250 ms after the event it announces, so a single read
    can come before the text it is meant to catch.
    """
    return page.evaluate(
        """([selector, milliseconds]) => new Promise((resolve) => {
            const texts = new Set();
            const end = performance.now() + milliseconds;
            const read = () => {
                texts.add(document.querySelector(selector).textContent);
                if (performance.now() < end) requestAnimationFrame(read);
                else resolve([...texts]);
            };
            read();
        })""",
        [GRID_SAYS, milliseconds],
    )


def _toggle_show_hidden(page):
    page.locator("#playlists-overview-show-hidden").evaluate(
        "element => element.click()"
    )


def _hide_every_row_under_a_filter(page, origin):
    """Leave the overview empty just after its filter matched no playlist."""
    page.goto(f"{origin}/playlists")
    _expect(page, REASON, ALL_HIDDEN)
    _toggle_show_hidden(page)
    page.locator("#playlists-overview-grid .ag-row").first.wait_for()
    _expect(page, OVERVIEW_SAYS, "")
    page.locator(FILTER).fill("no such playlist")
    _expect(page, GRID_SAYS, "No playlists match the filter.")
    _toggle_show_hidden(page)
    page.locator(REASON).wait_for()


def test_the_reason_replaces_the_loading_announcement(tables_page, tables_origin):
    page = tables_page
    held = _hold_the_rows(page, "playlist-scenarios-grid")
    page.goto(f"{tables_origin}/playlists/NotACode")
    _expect(page, GRID_SAYS, "Loading...")
    _expect(page, SCENARIOS_SAY, "")
    playwright.expect(page.locator(REASON)).to_have_count(0)

    held.pop().fallback()

    _expect(page, REASON, "No imported playlist has the code NotACode.")
    _expect(page, SCENARIOS_SAY, "No imported playlist has the code NotACode.")
    _expect(page, GRID_SAYS, "")


def test_a_loading_announcement_never_follows_the_reason(tables_page, tables_origin):
    """Rows that come back at once beat the grid's own delayed "Loading..."."""
    page = tables_page
    _hold_the_grids_announcements(page)
    held = _hold_the_rows(page, "playlists-overview-grid")
    page.goto(f"{tables_origin}/playlists")
    page.locator(".ag-overlay-loading-wrapper").wait_for()
    held.pop().fallback()
    page.locator(REASON).wait_for()

    assert _grid_says_over_time(page, 2500) == [""]
    assert "Loading..." in page.evaluate("window.writtenUnderReason")
    _expect(page, OVERVIEW_SAYS, ALL_HIDDEN)


def test_the_reason_replaces_the_filter_announcement(tables_page, tables_origin):
    page = tables_page
    _hide_every_row_under_a_filter(page, tables_origin)

    _expect(page, REASON, ALL_HIDDEN)
    _expect(page, f"{REASON} b", "Show hidden")
    _expect(page, OVERVIEW_SAYS, ALL_HIDDEN)
    _expect(page, GRID_SAYS, "")


def test_rows_that_return_at_once_leave_no_announcement(tables_page, tables_origin):
    page = tables_page
    _hide_every_row_under_a_filter(page, tables_origin)

    page.locator(FILTER).fill("")
    _toggle_show_hidden(page)
    page.locator("#playlists-overview-grid .ag-row").first.wait_for()

    assert _grid_says_over_time(page) == [""]
    _expect(page, OVERVIEW_SAYS, "")


def test_a_rebuild_does_not_repeat_the_reason(tables_page, tables_origin):
    """The overview rebuilds its rows each second while percentiles update."""
    page = tables_page
    page.goto(f"{tables_origin}/playlists")
    _expect(page, OVERVIEW_SAYS, ALL_HIDDEN)
    page.evaluate(
        """(selector) => {
            window.changes = 0;
            new MutationObserver(() => { window.changes += 1; }).observe(
                document.querySelector(selector),
                {childList: true, characterData: true, subtree: true},
            );
        }""",
        OVERVIEW_SAYS,
    )

    for refresh in (101, 102):
        with page.expect_response(
            lambda response: (
                "playlists-overview-grid.rowData" in (response.request.post_data or "")
            )
        ):
            page.evaluate(
                "data => dash_clientside.set_props('playlists-rows-refresh', {data})",
                refresh,
            )
    page.wait_for_timeout(300)

    assert page.evaluate("window.changes") == 0


def test_the_reason_leaves_the_grids_own_instructions(tables_page, tables_origin):
    page = tables_page
    _hide_every_row_under_a_filter(page, tables_origin)

    page.locator('#playlists-overview-grid .ag-header-cell[col-id="name"]').focus()
    page.keyboard.press("Enter")

    playwright.expect(page.locator(GRID_SAYS)).to_contain_text("Press ENTER to sort")
    assert "Press ENTER to sort" in _grid_says_over_time(page)[-1]
    _expect(page, OVERVIEW_SAYS, ALL_HIDDEN)


def test_an_outdated_message_leaves_a_joined_announcement(tables_page, tables_origin):
    """The grid joins everything it has queued into one announcement."""
    page = tables_page
    _hold_the_grids_announcements(page)
    page.goto(f"{tables_origin}/playlists")
    page.locator(REASON).wait_for()
    _toggle_show_hidden(page)
    page.locator("#playlists-overview-grid .ag-row").first.wait_for()
    page.locator(FILTER).fill("no such playlist")
    page.locator(".ag-overlay-no-matching-rows-wrapper").wait_for()
    _toggle_show_hidden(page)
    page.locator(REASON).wait_for()

    page.locator('#playlists-overview-grid .ag-header-cell[col-id="name"]').focus()
    page.keyboard.press("Enter")

    drawn = _grid_says_over_time(page, 2500)
    assert "No playlists match the filter.. Press ENTER to sort" in page.evaluate(
        "window.writtenUnderReason"
    )
    assert drawn[-1] == "Press ENTER to sort"
    assert not any("No playlists match" in said for said in drawn)
    _expect(page, OVERVIEW_SAYS, ALL_HIDDEN)
