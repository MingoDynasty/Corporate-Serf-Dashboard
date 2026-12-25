"""Hold the Leaderboards page's promise on real page loads.

The page contacts KovaaK's only when the player picks a scenario or presses
Refresh. What a page load sends is decided by Dash and the browser together,
so a test that calls the callback proves nothing about it: these load the real
page, and count the requests that leave the app. Install the screenshots
dependency group to run them. They take the browser channel the linked-hover
regressions take, from ``CSD_HOVER_BROWSER``.
"""

import json
import os
import re
from datetime import timedelta

import pytest

from tests.leaderboards_app import (
    COUNTRY,
    NAME,
    STEAM_ID,
    Answer,
    FakeKovaaks,
    State,
    entry,
    serve,
)

playwright = pytest.importorskip("playwright.sync_api")

FRESH, OLD, BARE, OTHER, ODD = (
    "Fresh one",
    "Old one",
    "Bare one",
    "Other one",
    "Odd one",
)
IDS = {
    FRESH: 9_000_001,
    OLD: 9_000_002,
    BARE: 9_000_003,
    OTHER: 9_000_004,
    ODD: 9_000_005,
}
SCENARIO = "#leaderboards-scenario"
REFRESH = "#leaderboards-refresh"
LINE = "#leaderboards-line"
MESSAGE = "#leaderboards-message"
CHARTS = ".leaderboards-shows-charts"
TOAST = ".mantine-Notification-root"
# The bands' limits are the labels of shapes, and the median is an annotation.
NUMBERS = ".shapelayer text, .annotation-text"
LAST = "leaderboards-last-scenario"
NOT_LOADED = "This leaderboard isn't loaded yet. Click Refresh to load it."
NOT_PICKED = "Select a scenario to load its leaderboard from KovaaK's."
FAILED = "Couldn't load this leaderboard. Click Refresh to try again."
# What a stored copy and an answer from the fake KovaaK's read as.
STORED = "Top 100 of 1,234 players"
FETCHED = "Top 100 of 40,381 players"


@pytest.fixture(scope="module")
def fake():
    server = FakeKovaaks()
    yield server
    server.close()


@pytest.fixture(scope="module")
def app(tmp_path_factory, fake):
    state = State(tmp_path_factory.mktemp("lb"), IDS)
    with serve(state, fake) as origin:
        state.origin = origin
        yield state


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as runtime:
        channel = os.environ.get("CSD_HOVER_BROWSER")
        if channel == "firefox":
            opened = runtime.firefox.launch()
        elif channel == "moz-firefox":
            # The installed Firefox, with nothing for Playwright to download.
            opened = runtime.firefox.launch(channel=channel)
        else:
            opened = runtime.chromium.launch(channel=channel)
        yield opened
        opened.close()


class Player:
    """A browser window on the page, and what a player does in it."""

    def __init__(self, context, app, fake):
        self.context, self.app, self.fake = context, app, fake
        self.page = context.new_page()

    def open(self, shows=None):
        self.page.goto(f"{self.app.origin}/leaderboards")
        if shows:
            self.sees(shows)

    def pick(self, scenario):
        self.page.click(SCENARIO)
        self.page.locator("[role=option]").get_by_text(scenario, exact=True).click()

    def clear(self):
        self.page.locator(".leaderboards-scenario button").first.click()

    def refresh(self):
        self.page.click(REFRESH)

    def sees(self, text):
        """Wait until the page is showing a message, or a line over charts."""
        message = text in (NOT_LOADED, NOT_PICKED, FAILED)
        # The page hides what it isn't showing, and leaves its text in place.
        shown = self.page.locator(f"{MESSAGE if message else LINE}:visible")
        playwright.expect(shown).to_contain_text(text, timeout=15_000)

    def settled(self):
        """Give a late answer or a stray request the time to land."""
        self.page.wait_for_timeout(500)
        return self.fake.asked()

    def shown(self):
        """Return everything an answer can change on the page."""
        return self.page.evaluate(
            """() => [
                document.getElementById('leaderboards-page').className,
                document.getElementById('leaderboards-line').innerText,
                document.getElementById('leaderboards-message').innerText,
                document.getElementById('leaderboards-scenario').value,
                document.getElementById('leaderboards-refresh').outerHTML,
                ...[...document.querySelectorAll('.leaderboards-chart')].map(
                    (chart) => chart.getAttribute('aria-label')),
                dash_component_api.getLayout('leaderboards-table').props.rowData,
            ]"""
        )

    def remembered(self):
        return self.page.evaluate("id => localStorage.getItem(id)", LAST)


@pytest.fixture
def player(browser, app, fake):
    for number in IDS.values():
        app.forget(number)
        fake._answers[number].clear()
    app.store(IDS[FRESH])
    app.store(IDS[OLD], age=timedelta(days=8))
    fake.asked()
    context = browser.new_context()
    yield Player(context, app, fake)
    context.close()


def _remembering(player, scenario):
    """Have the browser remember a scenario before the page first opens."""
    player.page.goto(f"{player.app.origin}/settings")
    player.page.evaluate(
        "([id, name]) => localStorage.setItem(id, JSON.stringify(name))",
        [LAST, scenario],
    )


# --- Opening the page sends nothing -----------------------------------------------


@pytest.mark.parametrize(
    ("scenario", "shows"),
    [
        (None, NOT_PICKED),
        (FRESH, STORED),
        (OLD, STORED),
        (BARE, NOT_LOADED),
        ("A scenario the app has no ID for", NOT_PICKED),
    ],
    ids=["none", "fresh copy", "old copy", "no copy", "no longer known"],
)
def test_opening_the_page_sends_nothing(player, scenario, shows):
    if scenario:
        _remembering(player, scenario)
    player.open(shows)
    assert player.settled() == []

    # And the first pick after it is a pick.
    player.pick(OTHER)
    player.sees(FETCHED)
    assert player.settled() == [IDS[OTHER]]


def test_a_scenario_no_longer_known_is_forgotten(player):
    _remembering(player, "A scenario the app has no ID for")
    player.open(NOT_PICKED)
    assert player.remembered() in (None, "null")
    assert player.page.input_value(SCENARIO) == ""
    assert player.page.is_disabled(REFRESH)


def test_every_way_back_to_the_page_is_an_open(player):
    """Reload, in-app link, Back, a new tab, and a new browser session."""
    page = player.page
    player.open(NOT_PICKED)
    player.pick(BARE)
    player.sees(FETCHED)
    assert player.settled() == [IDS[BARE]]
    # With no copy to draw, a rule that fetches on an open would have to.
    player.app.forget(IDS[BARE])

    page.reload()
    player.sees(NOT_LOADED)
    page.click("#navbar-settings")
    page.wait_for_url("**/settings")
    page.click("#navbar-leaderboards")
    player.sees(NOT_LOADED)
    page.click("#navbar-settings")
    page.wait_for_url("**/settings")
    page.go_back()
    player.sees(NOT_LOADED)
    assert player.settled() == []

    second = Player(player.context, player.app, player.fake)
    second.open(NOT_LOADED)
    assert second.settled() == []
    second.pick(OTHER)
    second.sees(FETCHED)
    # The first tab hears of the pick and does nothing about it.
    assert second.settled() == [IDS[OTHER]]
    player.sees(NOT_LOADED)
    player.app.forget(IDS[OTHER])
    page.reload()
    player.sees(NOT_LOADED)
    assert page.input_value(SCENARIO) == OTHER
    assert player.settled() == []

    session = player.context.browser.new_context(
        storage_state=player.context.storage_state()
    )
    third = Player(session, player.app, player.fake)
    third.open(NOT_LOADED)
    assert third.page.input_value(SCENARIO) == OTHER
    assert third.settled() == []
    session.close()

    player.pick(BARE)
    player.sees(FETCHED)
    assert player.settled() == [IDS[BARE]]


def test_coming_back_before_the_other_page_has_drawn_is_an_open(player):
    """Dash then puts the page's layout into the components still on screen."""
    page = player.page
    _remembering(player, BARE)
    player.open(NOT_LOADED)
    for _ in range(3):
        page.evaluate(
            """() => {
                document.getElementById('navbar-settings').click();
                setTimeout(() => history.back(), 0);
            }"""
        )
        assert player.settled() == []
        player.sees(NOT_LOADED)
        assert page.input_value(SCENARIO) == BARE
        assert json.loads(player.remembered()) == BARE


def test_a_reload_during_a_slow_pick_does_not_ask_again(player):
    slow = player.fake.will_answer(IDS[BARE], Answer(held=True))
    player.open(NOT_PICKED)
    player.pick(BARE)
    playwright.expect(player.page.get_by_text("Loading…", exact=True)).to_be_visible()
    assert player.settled() == [IDS[BARE]]

    player.page.reload()
    player.sees(NOT_LOADED)
    assert player.page.input_value(SCENARIO) == BARE
    slow.release()
    assert player.settled() == []
    # The answer was good, so it was stored for the next open.
    player.page.reload()
    player.sees(FETCHED)
    assert player.settled() == []


# --- What does send a request -----------------------------------------------------


def test_what_the_player_asks_for_is_one_request_each(player):
    player.open(NOT_PICKED)
    player.pick(FRESH)
    player.sees(STORED)
    assert player.settled() == []

    player.pick(OLD)
    player.sees(FETCHED)
    assert player.settled() == [IDS[OLD]]

    player.refresh()
    assert player.settled() == [IDS[OLD]]

    player.clear()
    player.sees(NOT_PICKED)
    assert player.remembered() in (None, "null")
    assert player.settled() == []

    player.app.forget(IDS[OLD])
    player.pick(OLD)
    player.sees(FETCHED)
    assert player.settled() == [IDS[OLD]]


@pytest.mark.parametrize("leave", ["Tab", "Escape", "click"])
def test_looking_through_the_list_is_not_a_pick(player, leave):
    """Typing, highlighting an option and leaving the field select nothing."""
    page = player.page
    player.open(NOT_PICKED)
    page.click(SCENARIO)
    page.keyboard.type("one", delay=20)
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    if leave == "click":
        page.mouse.click(700, 500)
    else:
        page.keyboard.press(leave)
    assert player.settled() == []
    assert page.locator(MESSAGE).inner_text() == NOT_PICKED
    assert player.remembered() in (None, "null")


def test_no_request_names_a_player(player):
    player.open(NOT_PICKED)
    player.pick(BARE)
    player.sees(FETCHED)
    (asked,) = player.fake.requests
    assert set(asked) == {"url", "leaderboardId", "max", "page"}
    assert asked["url"].endswith("/leaderboard/scores/global")


# --- Only the latest action's answer is drawn -------------------------------------


@pytest.mark.parametrize("status", [200, 500], ids=["good", "failed"])
@pytest.mark.parametrize("later", ["pick", "pick and back", "stored pick", "clear"])
def test_a_late_answer_changes_nothing_on_screen(player, later, status):
    page = player.page
    slow = player.fake.will_answer(
        IDS[BARE], Answer(count=7, total=7, held=True, status=status)
    )
    player.open(NOT_PICKED)
    player.pick(BARE)
    if later == "clear":
        player.clear()
        player.sees(NOT_PICKED)
    elif later == "stored pick":
        player.pick(FRESH)
        player.sees(STORED)
    else:
        player.pick(OTHER)
        player.sees(FETCHED)
        if later == "pick and back":
            player.pick(BARE)
            player.sees(FETCHED)
    before = player.shown()

    slow.release()
    player.settled()
    assert player.shown() == before
    assert page.locator(TOAST).count() == 0
    stored = player.app.stored / f"{IDS[BARE]}.json"
    if later == "pick and back":
        # The second request's answer was stored first, and stays.
        assert json.loads(stored.read_text("utf-8"))["total_players"] == 40_381
    else:
        assert stored.exists() is (status == 200)


def test_a_late_refresh_failure_raises_no_toast(player):
    slow = player.fake.will_answer(IDS[FRESH], Answer(status=500, held=True))
    player.open(NOT_PICKED)
    player.pick(FRESH)
    player.sees(STORED)
    player.refresh()
    playwright.expect(player.page.locator(REFRESH)).to_have_attribute(
        "data-loading", "true"
    )
    player.pick(OTHER)
    player.sees(FETCHED)
    playwright.expect(player.page.locator(REFRESH)).not_to_have_attribute(
        "data-loading", "true"
    )
    slow.release()
    player.settled()
    assert player.page.locator(TOAST).count() == 0
    player.sees(FETCHED)


def test_an_answer_the_browser_already_holds_is_checked_against_the_action(player):
    """The player can act between an answer's arrival and its drawing."""
    player.open(NOT_PICKED)
    player.pick(FRESH)
    player.sees(STORED)
    player.page.evaluate(
        """() => {
            const {props} = dash_component_api.getLayout('leaderboards-answer');
            dash_clientside.set_props('leaderboards-answer', {
                data: {...props.data, number: props.data.number - 1, charts: null,
                       message: 'An earlier answer'},
            });
        }"""
    )
    player.settled()
    assert "An earlier answer" not in player.page.locator("body").inner_text()
    assert player.page.locator(CHARTS).count() == 1


# --- What each state shows --------------------------------------------------------


def test_a_refresh_keeps_the_charts_and_says_it_is_working(player):
    slow = player.fake.will_answer(IDS[OLD], Answer(held=True))
    _remembering(player, OLD)
    player.open(STORED)
    playwright.expect(player.page.locator(LINE)).to_have_text(
        f"{STORED} · Last updated 8 days ago"
    )
    player.refresh()
    playwright.expect(player.page.locator(REFRESH)).to_have_attribute(
        "data-loading", "true"
    )
    playwright.expect(player.page.locator(REFRESH)).to_be_disabled()
    assert player.page.locator(CHARTS).count() == 1
    player.sees(STORED)
    slow.release()
    playwright.expect(player.page.locator(LINE)).to_have_text(
        f"{FETCHED} · Last updated just now"
    )
    playwright.expect(player.page.locator(REFRESH)).to_be_enabled()
    assert player.page.locator(TOAST).count() == 0


def test_a_failed_refresh_is_answered_and_the_next_good_one_takes_it_down(player):
    page = player.page
    player.fake.will_answer(IDS[OLD], Answer(status=500), Answer())
    _remembering(player, OLD)
    player.open(STORED)
    player.refresh()
    toast = page.locator(TOAST)
    playwright.expect(toast).to_contain_text("Refresh failed · data from cache")
    playwright.expect(toast).to_contain_text(
        "Couldn't refresh. The leaderboard shown is from cache."
    )
    playwright.expect(page.locator(LINE)).to_have_text(
        f"{STORED} · Last updated 8 days ago · from cache"
    )
    player.refresh()
    player.sees(FETCHED)
    playwright.expect(toast).to_have_count(0, timeout=2_000)


def test_a_failed_refresh_with_no_copy_is_answered_until_a_pick(player):
    player.fake.will_answer(IDS[BARE], Answer(status=500), Answer(status=500))
    player.open(NOT_PICKED)
    player.pick(BARE)
    player.sees(FAILED)
    # A failed pick says so in place, and needs no toast.
    assert player.page.locator(TOAST).count() == 0
    assert player.page.locator(LINE).inner_text() == ""

    player.refresh()
    toast = player.page.locator(TOAST)
    playwright.expect(toast).to_contain_text("Leaderboard refresh failed")
    playwright.expect(toast).to_contain_text("Couldn't load this leaderboard.")
    player.sees(FAILED)
    player.pick(FRESH)
    player.sees(STORED)
    playwright.expect(toast).to_have_count(0, timeout=2_000)


def test_an_empty_leaderboard_says_so_and_can_be_refreshed(player):
    player.fake.will_answer(IDS[ODD], Answer(count=0, total=0))
    player.open(NOT_PICKED)
    player.pick(ODD)
    playwright.expect(player.page.locator(MESSAGE)).to_have_text(
        "This leaderboard has no scores yet."
    )
    player.sees("0 players · Last updated just now")
    playwright.expect(player.page.locator(REFRESH)).to_be_enabled()


def test_the_charts_and_the_table_are_drawn(player):
    page = player.page
    player.fake.will_answer(
        IDS[ODD],
        Answer(
            total=12,
            entries=[
                entry(rank, accuracy=70_000 + rank * 1_000, cm360=value)
                for rank, value in enumerate(
                    [0, None, 4.99, *[40 + 2 * n for n in range(9)]], 1
                )
            ],
        ),
    )
    player.open(NOT_PICKED)
    player.pick(ODD)
    player.sees("All 12 players")
    accuracy = page.locator("#leaderboards-accuracy-chart")
    playwright.expect(accuracy).to_have_attribute(
        "aria-label",
        "Accuracy of 12 players. Median 76.5%. Middle 50%: 73.8% to 79.3%."
        " Middle 80%: 72.1% to 80.9%.",
    )
    playwright.expect(accuracy.locator(NUMBERS)).to_have_count(5)
    sensitivity = page.locator("#leaderboards-sensitivity-chart")
    playwright.expect(sensitivity).to_have_attribute(
        "aria-label", "Sensitivity, known for 9 of 12 players."
    )
    playwright.expect(sensitivity.locator(".xtitle")).to_have_text(
        "cm/360 · known for 9 of 12 players"
    )
    # Neither chart is left at the size plotly gives one that has no box.
    for chart in (accuracy, sensitivity):
        page.wait_for_function(
            """id => {
                const box = document.getElementById(id);
                const svg = box.querySelector('.main-svg');
                return Math.abs(svg.clientWidth - box.clientWidth) < 3
                    && Math.abs(svg.clientHeight - box.clientHeight) < 3;
            }""",
            arg=chart.get_attribute("id"),
        )

    column = page.locator('#leaderboards-table .ag-cell[col-id="cm360"]')
    header = page.locator('#leaderboards-table .ag-header-cell[col-id="cm360"]')
    known = [f"{40 + 2 * n:.1f}" for n in range(9)]
    header.click()
    playwright.expect(column).to_have_text([*known, "N/A", "N/A", "N/A"])
    header.click()
    playwright.expect(column).to_have_text([*known[::-1], "N/A", "N/A", "N/A"])


def _chart_shows(page, chart, numbers, faded=()):
    """Check a chart's numbers, its bands, and which legend entries are faded."""
    box = page.locator(f"#leaderboards-{chart}-chart")
    playwright.expect(box.locator(NUMBERS)).to_have_text(numbers)
    bands = (len(numbers) - 1) // 2
    # A band is two parts and the shapes of its two limits.
    playwright.expect(box.locator(".shapelayer path")).to_have_count(4 * bands + 2)
    entries = box.locator(".legend .traces")
    for index, name in enumerate(("Middle 50%", "Middle 80%")):
        playwright.expect(entries.nth(index)).to_have_text(name)
        playwright.expect(entries.nth(index)).to_have_css(
            "opacity", "0.5" if name in faded else "1"
        )


def _click_band(page, index):
    page.locator("#leaderboards-accuracy-chart .legendtoggle").nth(index).click()


def test_a_click_on_a_bands_legend_entry_hides_it_with_its_numbers(player):
    page = player.page
    player.open(NOT_PICKED)
    player.pick(FRESH)
    player.sees(STORED)
    whole = ["61.0%", "68.9%", "62.5%", "67.4%", "Median: 65.0%"]

    _chart_shows(page, "accuracy", whole)
    _click_band(page, 0)
    _chart_shows(page, "accuracy", [*whole[:2], whole[4]], faded=["Middle 50%"])
    # plotly's tip offers a double-click, which these charts don't have. It goes
    # by itself, so a check that waits would pass with it on screen.
    assert page.locator(".notifier-note").count() == 0
    # The other chart has a legend of its own.
    others = ["31.0", "38.9", "32.5", "37.4", "Median: 35.0"]
    _chart_shows(page, "sensitivity", others)
    _click_band(page, 0)
    _chart_shows(page, "accuracy", whole)
    _click_band(page, 1)
    _chart_shows(page, "accuracy", whole[2:], faded=["Middle 80%"])
    # A redraw brings the band back, and the entry with it. Each scheme comes
    # up again after a click on its own figure.
    for _scheme in ("dark", "light", "dark", "light"):
        page.click("#color-scheme-switch")
        _chart_shows(page, "accuracy", whole)
        _click_band(page, 1)
        _chart_shows(page, "accuracy", whole[2:], faded=["Middle 80%"])
    player.pick(OTHER)
    player.sees(FETCHED)
    _chart_shows(page, "accuracy", ["77.3%"] * 4 + ["Median: 77.3%"])


def test_a_click_on_a_legend_entry_never_reaches_the_chart_drawn_after_it(player):
    page = player.page
    player.open(NOT_PICKED)
    player.pick(FRESH)
    player.sees(STORED)
    slow = player.fake.will_answer(IDS[FRESH], Answer(held=True))
    player.refresh()
    _click_band(page, 0)
    slow.release()
    player.sees(FETCHED)
    # Longer than plotly holds a click back by default, which is 500 ms.
    page.wait_for_timeout(800)
    _chart_shows(page, "accuracy", ["77.3%"] * 4 + ["Median: 77.3%"])


def test_the_charts_follow_the_color_scheme_during_a_slow_refresh(player):
    page = player.page
    player.open(NOT_PICKED)
    player.pick(FRESH)
    player.sees(STORED)
    slow = player.fake.will_answer(IDS[FRESH], Answer(held=True))
    player.refresh()
    ink = "document.querySelector('#leaderboards-accuracy-graph .gtitle').style.fill"
    light = page.evaluate(ink)
    page.click("#color-scheme-switch")
    page.wait_for_function(f"light => {ink} !== light", arg=light, timeout=5_000)
    slow.release()
    player.sees(FETCHED)
    assert page.evaluate(ink) != light
    assert player.settled() == [IDS[FRESH]]


def test_refresh_is_described_to_a_screen_reader_all_along(player):
    player.open(NOT_PICKED)
    playwright.expect(player.page.locator(REFRESH)).to_have_accessible_description(
        "Fetch this leaderboard live from KovaaK's."
    )


# --- No player is named -----------------------------------------------------------


@pytest.mark.parametrize("kind", ["good", "unreadable", "refused", "garbled"])
def test_no_player_is_named_anywhere(player, kind):
    first = entry(1)
    fault = {
        "refused": {"status": 503, "reason": NAME},
        "garbled": {"garbled": True},
    }.get(kind, {})
    if kind == "unreadable":
        # The model's error for each of these quotes the value it refused.
        first |= {"rank": NAME, "score": STEAM_ID + "x", "country": [COUNTRY]}
        first["steamId"] = int(STEAM_ID)
    # Refresh gets the same answer as the pick.
    for _ in range(2):
        player.fake.will_answer(
            IDS[ODD], Answer(total=2, entries=[first, entry(2)], **fault)
        )
    player.open(NOT_PICKED)
    player.pick(ODD)
    player.sees("All 2 players" if kind == "good" else FAILED)
    player.refresh() if kind != "good" else None
    player.settled()

    kept = [
        path.read_text(encoding="utf-8")
        for folder in (player.app.logs, player.app.stored)
        for path in folder.rglob("*")
        if path.is_file()
    ]
    output = (player.app.folder / "server.log").read_text(encoding="utf-8")
    page = player.page.content() + player.page.evaluate(
        "() => JSON.stringify(dash_component_api.getLayout('leaderboards-answer').props)"
    )
    for text in (*kept, output, page):
        for private in (NAME, STEAM_ID, STEAM_ID[:10], COUNTRY):
            assert private not in text
    if kind == "refused":
        assert "HTTP 503 for http" in output
    if kind == "garbled":
        assert "Couldn't parse the headers of a response" in output
    if kind == "unreadable":
        # What it does say is which fields were wrong, and how.
        assert re.search(
            r'Unusable leaderboard response for "Odd one".*'
            r"data\.\*\.steamId \(string_type\).*data\.\*\.rank \(int_parsing\)",
            output,
        ) or re.search(r"data\.\*\.rank \(int_parsing\)", output)


# --- A username that was cleared --------------------------------------------------


def test_a_learned_scenario_stays_after_the_username_is_cleared(
    browser, fake, tmp_path
):
    """Its ID came from the player's account, and says nothing about them."""
    state = State(tmp_path, {BARE: IDS[BARE]})
    fake.asked()
    with serve(state, fake) as origin:
        state.origin = origin
        context = browser.new_context()
        player = Player(context, state, fake)
        _remembering(player, BARE)
        player.open(NOT_LOADED)
        assert player.page.input_value(SCENARIO) == BARE
        assert player.settled() == []
        context.close()
