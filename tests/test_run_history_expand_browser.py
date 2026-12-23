"""Change scenario on the real Run History page: what the run list opens and shows.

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
from datetime import datetime, timedelta
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pytest

playwright = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]
FIRST = "First sample"
SECOND = "Second sample"
# One more session than the list loads at a time, and none of the others'.
LONG = "Long sample"
# Played in the sessions of the long one, so its list is as long.
LONG_TOO = "Second long sample"
# How many days ago each scenario was played, one session a day. The two short
# ones share the newest session and day 3, and no other.
DAYS_AGO = {
    FIRST: (1, 3, 5),
    SECOND: (1, 2, 3, 4),
    LONG: tuple(range(10, 41)),
    LONG_TOO: tuple(range(10, 41)),
}
SCENARIO_DROPDOWN = "#run-history-scenario"
EXPAND_BUTTON = "#run-history-list-expand-all"
LIST_BODY = "#run-history-list-grid .ag-body-viewport"


@pytest.fixture(scope="module")
def expand_server(tmp_path_factory):
    state = tmp_path_factory.mktemp("expand-app")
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
    noon = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    for minute, (scenario, days_ago) in enumerate(DAYS_AGO.items()):
        for days in days_ago:
            ended = noon - timedelta(days=days) + timedelta(minutes=minute)
            name = f"{scenario} - Challenge - {ended:%Y.%m.%d-%H.%M.%S} Stats.csv"
            (stats / name).write_text(
                f"Score:,{100 + days}\nScenario:,{scenario}\n"
                "Sens Scale:,Valorant\nSens Increment:,0.199886\n"
                "Horiz Sens:,0.2\nDPI:,1600\n"
                "Weapon,Shots,Hits,Damage Done,Damage Possible,,Sens Scale,Horiz Sens,"
                "Vert Sens,FOV,Hide Gun,Crosshair,Crosshair Scale,Crosshair Color,"
                "ADS Sens,ADS Zoom Scale\nRifle,100,70,0,0\n",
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
                pytest.fail("The isolated run list app did not start.")
            yield origin
        finally:
            process.terminate()
            process.wait(timeout=15)


@pytest.fixture(scope="module")
def expand_browser():
    with playwright.sync_playwright() as runtime:
        channel = os.environ.get("CSD_HOVER_BROWSER")
        browser = (
            runtime.firefox.launch()
            if channel == "firefox"
            else runtime.chromium.launch(channel=channel)
        )
        yield browser
        browser.close()


@pytest.fixture
def expand_page(expand_browser, expand_server):
    """Open the first scenario in a browser that remembers nothing yet."""
    context = expand_browser.new_context(viewport={"width": 1960, "height": 1080})
    context.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(expand_server + "/")
            else route.abort()
        ),
    )
    page = context.new_page()
    page.set_default_timeout(15_000)
    page.on("pageerror", lambda error: print("BROWSER ERROR:", error))
    page.goto(f"{expand_server}/run-history?scenario={FIRST.replace(' ', '%20')}")
    wait_for_list(page, FIRST)
    yield page
    context.close()


def wait_for_list(page, scenario):
    """Wait until the list on screen is This scenario's, of ``scenario``."""
    page.wait_for_function(
        """name => {
        const list = window.runHistoryList;
        const grid = document.querySelector(
            '#run-history-list-grid [role="grid"], #run-history-list-grid [role="treegrid"]');
        return list?.api && !list.api.isDestroyed() && list.view === 'scenario'
            && grid?.getAttribute('aria-label') === `Runs of ${name}, by session`;
    }""",
        arg=scenario,
    )


def select(page, scenario):
    field = page.locator(SCENARIO_DROPDOWN)
    field.click()
    field.fill(scenario)
    page.get_by_role("option", name=scenario, exact=True).click()
    wait_for_list(page, scenario)


def expand_all(page):
    """Press Expand all and wait for the rows, which open after the click returns."""
    page.get_by_role("button", name="Expand all", exact=True).click()
    playwright.expect(page.locator(EXPAND_BUTTON)).to_have_text("Collapse all")


def collapse_all(page):
    page.get_by_role("button", name="Collapse all", exact=True).click()
    playwright.expect(page.locator(EXPAND_BUTTON)).to_have_text("Expand all")


def show_view(page, label, view):
    page.get_by_text(label, exact=True).click()
    page.wait_for_function("view => window.runHistoryList.view === view", arg=view)


def session_rows(page):
    """Return each session row of the view on screen, newest first, and whether
    the rows under it show.
    """
    return page.evaluate("""() => {
        const api = window.runHistoryList.api;
        const nodes = [api.getPinnedTopRow(0)];
        api.forEachNode(node => nodes.push(node));
        const shown = {};
        const sessions = [];
        nodes.forEach(node => {
            if (node.data.kind === 'session') sessions.push(node.data.id);
            else if (node.displayed) shown[node.data.sid] = true;
        });
        return sessions.map(id => Boolean(shown[id]));
    }""")


def expect_sessions(page, opened, button):
    """Expect the sessions open or closed as listed, and what the button offers."""
    playwright.expect(page.locator(EXPAND_BUTTON)).to_have_text(button)
    assert session_rows(page) == opened


# Keeps the list's rows back until ``releaseTheRows`` is called. Held in the
# page and not by Playwright's routing, which can let a request go by itself and
# then refuses to be told to.
HOLD_THE_ROWS = """() => {
    const send = window.fetch;
    const released = new Promise(resolve => { window.releaseTheRows = resolve; });
    window.fetch = async (...request) => {
        const asked = String(request[1]?.body);
        if (asked.includes('"id":"run-history-list-model"')) await released;
        return send(...request);
    };
}"""


def reload_with_the_rows_held(page):
    page.add_init_script(f"({HOLD_THE_ROWS})()")
    page.reload()


def press_ahead_of_the_rows(page, name="Expand all"):
    """Press the button, and wait until the list's script has heard it."""
    page.evaluate("""() => {
        const list = window.runHistoryList;
        const toggleAll = list.toggleAll;
        list.toggleAll = (...args) => { toggleAll(...args); window.pressed = true; };
    }""")
    page.get_by_role("button", name=name, exact=True).click()
    page.wait_for_function("() => window.pressed")


def click_session(page, number):
    """Press the toggle of one session row, counting from the newest."""
    page.locator("#run-history-list-grid .run-list-session .run-list-toggle").nth(
        number - 1
    ).click()


def scroll_list(page, top):
    page.locator(LIST_BODY).evaluate("(body, top) => { body.scrollTop = top; }", top)
    page.wait_for_function(
        "([body, top]) => document.querySelector(body).scrollTop === top",
        arg=[LIST_BODY, top],
    )


def press_in_place(button):
    """Press a button where it is: Playwright's own click can scroll the list."""
    button.evaluate("button => button.click()")


def scrolled(page):
    return page.locator(LIST_BODY).evaluate("body => body.scrollTop")


def show_older_sessions(page):
    """Load the next sessions, and return how far down the list was at the press.

    The end is reached twice: the grid estimates a row's height until it draws
    the row, so the first time it is short of, or past, where the list ends.
    """
    button = page.get_by_role("button", name="Show older sessions", exact=True)
    for _ in range(2):
        page.evaluate("""() => {
            const api = window.runHistoryList.api;
            api.ensureIndexVisible(api.getDisplayedRowCount() - 1, 'bottom');
        }""")
        playwright.expect(button).to_be_in_viewport()
    at = scrolled(page)
    press_in_place(button)
    page.wait_for_function("() => window.runHistoryList.sessionLimit === 60")
    return at


def test_expand_all_and_collapse_all_carry_to_the_next_scenario(expand_page):
    page = expand_page
    expect_sessions(page, [True, False, False], "Expand all")

    expand_all(page)
    expect_sessions(page, [True] * 3, "Collapse all")
    select(page, SECOND)
    expect_sessions(page, [True] * 4, "Collapse all")

    # Every session the button opened closes, the first scenario's own too.
    collapse_all(page)
    expect_sessions(page, [False] * 4, "Expand all")
    select(page, FIRST)
    expect_sessions(page, [False] * 3, "Expand all")


def test_a_list_all_open_on_arrival_does_not_expand_the_next_one(expand_page):
    """Only the button sets how sessions start, never the rows that are open."""
    page = expand_page
    click_session(page, 2)
    click_session(page, 3)
    expect_sessions(page, [True] * 3, "Collapse all")

    select(page, SECOND)

    # Day 3 was opened by hand and is in both lists, so it stays open.
    expect_sessions(page, [True, False, True, False], "Expand all")


def test_a_row_closed_by_hand_stays_closed_until_the_next_press(expand_page):
    page = expand_page
    expand_all(page)
    click_session(page, 2)
    expect_sessions(page, [True, False, True], "Expand all")

    select(page, SECOND)
    expect_sessions(page, [True, True, False, True], "Expand all")

    expand_all(page)
    select(page, FIRST)
    expect_sessions(page, [True] * 3, "Collapse all")


def test_older_sessions_load_as_the_button_left_the_list(expand_page):
    page = expand_page
    select(page, LONG)
    expand_all(page)
    expect_sessions(page, [True] * 30, "Collapse all")

    show_older_sessions(page)

    expect_sessions(page, [True] * 32, "Collapse all")


def test_the_browser_remembers_each_views_choice(expand_page):
    page = expand_page
    expand_all(page)

    # A page drawn again inside the app, as a playlist table's link draws it.
    page.get_by_role("link", name="Home", exact=True).click()
    page.wait_for_function("() => window.runHistoryList.api.isDestroyed()")
    page.get_by_role("link", name="Run History", exact=True).click()
    wait_for_list(page, FIRST)
    expect_sessions(page, [True] * 3, "Collapse all")

    page.reload()
    wait_for_list(page, FIRST)
    expect_sessions(page, [True] * 3, "Collapse all")

    # All scenarios was never pressed, so it arrives as it always has.
    show_view(page, "All scenarios", "all")
    playwright.expect(page.locator(EXPAND_BUTTON)).to_have_text("Expand all")
    assert session_rows(page)[:2] == [True, False]
    show_view(page, "This scenario", "scenario")

    # After Collapse all, a page drawn again opens its first session, as one
    # whose button was never pressed does.
    collapse_all(page)
    page.reload()
    wait_for_list(page, FIRST)
    expect_sessions(page, [True, False, False], "Expand all")


def test_two_open_tabs_keep_each_others_view(expand_page, expand_server):
    """A press writes its own view's choice, and not this tab's copy of both."""
    page = expand_page
    other = page.context.new_page()
    other.set_default_timeout(15_000)
    other.goto(f"{expand_server}/run-history?scenario={FIRST.replace(' ', '%20')}")
    wait_for_list(other, FIRST)

    expand_all(page)
    show_view(other, "All scenarios", "all")
    expand_all(other)

    # The view switch is remembered too, so the reload shows the other tab's.
    page.reload()
    page.wait_for_function(
        "() => window.runHistoryList?.view === 'all'"
        " && window.runHistoryList.sessionIds.length > 0"
    )
    playwright.expect(page.locator(EXPAND_BUTTON)).to_have_text("Collapse all")
    assert all(session_rows(page))
    show_view(page, "This scenario", "scenario")
    expect_sessions(page, [True] * 3, "Collapse all")


def test_a_press_while_the_first_rows_load_counts_once_they_arrive(expand_page):
    page = expand_page
    reload_with_the_rows_held(page)

    press_ahead_of_the_rows(page)
    assert page.evaluate("() => window.runHistoryList.api") is None
    page.evaluate("() => window.releaseTheRows()")

    wait_for_list(page, FIRST)
    expect_sessions(page, [True] * 3, "Collapse all")
    select(page, SECOND)
    expect_sessions(page, [True] * 4, "Collapse all")


@pytest.mark.parametrize("pressed_view", ["scenario", "all"])
def test_a_press_while_the_first_rows_load_is_for_the_view_it_was_made_in(
    expand_page, pressed_view
):
    page = expand_page
    reload_with_the_rows_held(page)

    if pressed_view == "scenario":
        press_ahead_of_the_rows(page)
    page.get_by_text("All scenarios", exact=True).click()
    if pressed_view == "all":
        press_ahead_of_the_rows(page)
    page.evaluate("() => window.releaseTheRows()")

    page.wait_for_function(
        "() => window.runHistoryList.view === 'all'"
        " && window.runHistoryList.sessionIds.length > 0"
    )
    pressed, other = "Collapse all", "Expand all"
    in_all, in_scenario = (
        (pressed, other) if pressed_view == "all" else (other, pressed)
    )
    playwright.expect(page.locator(EXPAND_BUTTON)).to_have_text(in_all)
    assert session_rows(page)[:2] == [True, pressed_view == "all"]
    show_view(page, "This scenario", "scenario")
    rest = pressed_view == "scenario"
    expect_sessions(page, [True, rest, rest], in_scenario)


def test_a_press_just_after_a_change_of_view_is_for_the_new_view(expand_page):
    page = expand_page
    page.evaluate(HOLD_THE_ROWS)
    page.get_by_text("All scenarios", exact=True).click()

    press_ahead_of_the_rows(page)
    assert page.evaluate("() => window.runHistoryList.view") == "scenario"
    page.evaluate("() => window.releaseTheRows()")

    page.wait_for_function("() => window.runHistoryList.view === 'all'")
    playwright.expect(page.locator(EXPAND_BUTTON)).to_have_text("Collapse all")
    assert all(session_rows(page))
    show_view(page, "This scenario", "scenario")
    expect_sessions(page, [True, False, False], "Expand all")


def test_collapse_all_just_after_a_change_of_view_closes_the_first_session_too(
    expand_page,
):
    """The new view's first arrival opens nothing over a press made ahead of it."""
    page = expand_page
    expand_all(page)
    page.evaluate(HOLD_THE_ROWS)
    page.get_by_text("All scenarios", exact=True).click()

    press_ahead_of_the_rows(page, "Collapse all")
    page.evaluate("() => window.releaseTheRows()")

    page.wait_for_function("() => window.runHistoryList.view === 'all'")
    playwright.expect(page.locator(EXPAND_BUTTON)).to_have_text("Expand all")
    assert not any(session_rows(page))
    show_view(page, "This scenario", "scenario")
    expect_sessions(page, [True] * 3, "Collapse all")


def test_a_newly_selected_scenarios_list_starts_at_its_top(expand_page):
    page = expand_page
    select(page, LONG)
    expand_all(page)
    scroll_list(page, 600)

    select(page, LONG_TOO)

    expect_sessions(page, [True] * 30, "Collapse all")
    assert scrolled(page) == 0


def test_the_list_keeps_its_place_while_the_scenario_stays(expand_page):
    page = expand_page
    select(page, LONG)
    expand_all(page)
    kept = show_older_sessions(page)
    expect_sessions(page, [True] * 32, "Collapse all")
    assert kept > 0
    assert scrolled(page) == kept

    # All scenarios lists the same rows whatever is selected, so a name pressed
    # there leaves the reader on it.
    show_view(page, "All scenarios", "all")
    expand_all(page)
    scroll_list(page, 300)
    press_in_place(
        page.get_by_role("button", name=f"Show {LONG_TOO}", exact=True).first
    )
    playwright.expect(page.locator(SCENARIO_DROPDOWN)).to_have_value(LONG_TOO)
    page.wait_for_function(
        """name => {
        let marked = 0;
        window.runHistoryList.api.forEachNode(node => {
            if (node.data.kind === 'scenario' && node.data.sel
                && node.data.name === name) marked += 1;
        });
        return marked > 0;
    }""",
        arg=LONG_TOO,
    )
    assert scrolled(page) == 300
