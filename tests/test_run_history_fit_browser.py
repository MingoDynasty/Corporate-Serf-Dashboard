"""Fit the score axis to most runs on the real Run History page.

What the player's zooms, double-clicks and legend clicks do to a fitted view
is ``assets/homeGraphZoomFit.js`` working on plotly.js, so only a browser can
check it. Install the screenshots dependency group to run these regressions.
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
from types import SimpleNamespace
from urllib.error import URLError
from urllib.request import urlopen

import pytest

playwright = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]
# Its first run is far lower than the rest.
ONE = "One low run"
# Two far lower runs, and enough runs for both to go.
TWO = "Two low runs"
# The same, but the two ended in the same second.
TOGETHER = "Two low runs together"
# No run is far lower.
LEVEL = "Level sample"
OTHER = "Another scenario"
LADDER = "KovaaKsFitTestLadder"
SWITCH = "run-history-fit-to-most-runs-switch"
GRAPH = "#run-history-graph .js-plotly-plot"
STATE = """() => {
    const gd = document.querySelector('#run-history-graph .js-plotly-plot');
    const {xaxis, yaxis} = gd._fullLayout;
    const shown = item => item === undefined ? null
        : item.visible === undefined ? true : item.visible;
    const fit = gd.layout.meta?.scoreAxisFit;
    const same = fit && yaxis.range.every((end, i) => end === fit[i]);
    return {
        view: xaxis.autorange !== true ? 'zoomed'
            : same ? 'fitted' : yaxis.autorange === true ? 'every run' : 'other',
        arrows: shown(gd.data.find(t => t.name === 'Runs below the view')),
        note: shown((gd.layout.annotations || []).find(
            a => a.name === 'runs-below-the-view')),
    };
}"""
CLEAR_SPOT = """() => {
    const gd = document.querySelector('#run-history-graph .js-plotly-plot');
    const plot = gd.querySelector('.nsewdrag').getBoundingClientRect();
    const marks = [...gd.querySelectorAll('.points .point')].map(point => {
        const box = point.getBoundingClientRect();
        return [box.x + box.width / 2, box.y + box.height / 2];
    });
    for (let down = 0.1; down < 0.95; down += 0.05) {
        for (let across = 0.1; across < 0.95; across += 0.05) {
            const [x, y] = [plot.x + plot.width * across, plot.y + plot.height * down];
            if (marks.every(mark => Math.hypot(mark[0] - x, mark[1] - y) > 30)) {
                return [x, y];
            }
        }
    }
    throw new Error('No spot in the plot is clear of its marks.');
}"""
FITTED = {"view": "fitted", "arrows": True, "note": True}
EVERY_RUN = {"view": "every run", "arrows": False, "note": False}
ZOOMED = {"view": "zoomed", "arrows": False, "note": False}


def _write_run(folder, scenario, score, ended, copy=""):
    """Write a stats file as the game does, whole before the app can see it."""
    name = f"{scenario} - Challenge - {ended:%Y.%m.%d-%H.%M.%S} Stats{copy}.csv"
    written = folder.parent / name
    written.write_text(
        f"Score:,{score}\nScenario:,{scenario}\n"
        "Sens Scale:,cm/360\nHoriz Sens:,40\nDPI:,1600\n"
        "Weapon,Shots,Hits,Damage Done,Damage Possible,,Sens Scale,Horiz Sens,"
        "Vert Sens,FOV,Hide Gun,Crosshair,Crosshair Scale,Crosshair Color,"
        "ADS Sens,ADS Zoom Scale\nRifle,100,70,0,0\n",
        encoding="utf-8",
    )
    written.replace(folder / name)


@pytest.fixture(scope="module")
def fit_server(tmp_path_factory):
    state = tmp_path_factory.mktemp("fit-app")
    stats = state / "stats"
    stats.mkdir()
    (state / "data" / "playlists").mkdir(parents=True)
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
    ranks = [
        {"name": name, "color": "#888888", "threshold": threshold}
        for name, threshold in (("Bronze", 120), ("Silver", 260))
    ]
    (state / "data" / "playlists" / "ladder.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "name": "Fit ladder",
                "code": LADDER,
                "scenarios": [{"name": ONE, "ranks": ranks}],
            }
        ),
        encoding="utf-8",
    )
    noon = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    for hour, (scenario, count, low) in enumerate(
        (
            (ONE, 40, {0: 50}),
            (TWO, 120, {0: 50, 30: 60}),
            # Late enough for each band to have more runs over them than under.
            (TOGETHER, 120, {40: 50, 41: 60}),
            (LEVEL, 40, {}),
            (OTHER, 3, {}),
        )
    ):
        for index in range(count):
            second_of_pair = scenario == TOGETHER and index == 41
            # Ten runs a session, a session a day, the last one yesterday's.
            day, place = divmod(count - 1 - (40 if second_of_pair else index), 10)
            ended = noon - timedelta(days=day + 1, hours=hour, minutes=3 * place)
            copy = " (1)" if second_of_pair else ""
            # Spread wide enough for the lowest to be under the threshold line.
            score = low.get(index, 200 + index * 7 % 31)
            _write_run(stats, scenario, score, ended, copy)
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
                pytest.fail("The isolated fit app did not start.")
            yield SimpleNamespace(origin=origin, stats=stats)
        finally:
            process.terminate()
            process.wait(timeout=15)


@pytest.fixture(scope="module")
def fit_browser():
    with playwright.sync_playwright() as runtime:
        channel = os.environ.get("CSD_HOVER_BROWSER")
        browser = (
            runtime.firefox.launch()
            if channel == "firefox"
            else runtime.chromium.launch(channel=channel)
        )
        yield browser
        browser.close()


class _Chart:
    """The page's chart, and what a player does to it."""

    def __init__(self, page, origin):
        self.page = page
        self.origin = origin

    def open(self, scenario, playlist=None):
        query = f"scenario={scenario.replace(' ', '%20')}"
        if playlist:
            query += f"&playlist_code={playlist}"
        self.page.goto(f"{self.origin}/run-history?{query}")
        self.wait_for(scenario)

    def select(self, scenario):
        """Change scenario in place, which keeps the graph and what it remembers."""
        self.page.evaluate(
            "name => dash_clientside.set_props('run-history-scenario', {value: name})",
            scenario,
        )
        self.wait_for(scenario)

    def wait_for(self, scenario):
        self.page.wait_for_function(
            """name => {
            const gd = document.querySelector('#run-history-graph .js-plotly-plot');
            return gd?.layout?.title?.text === name && gd.data?.[0]?.ids?.length;
        }""",
            arg=scenario,
        )
        self.settle()

    def settle(self, quiet=500):
        """Wait until the chart has drawn nothing for ``quiet`` milliseconds."""
        self.page.evaluate("""() => {
            const gd = document.querySelector('#run-history-graph .js-plotly-plot');
            if (!gd.__draws) {
                gd.__draws = 1;
                gd.on('plotly_afterplot', () => {
                    gd.__lastDraw = performance.now();
                    gd.__draws += 1;
                });
            }
            gd.__lastDraw = performance.now();
        }""")
        self.page.wait_for_function(
            f"""quiet => performance.now()
                - document.querySelector('{GRAPH}').__lastDraw >= quiet""",
            arg=quiet,
        )

    def state(self):
        return self.page.evaluate(STATE)

    def ranges(self):
        return self.page.evaluate(
            f"""() => {{
            const {{xaxis, yaxis}} = document.querySelector('{GRAPH}')._fullLayout;
            return {{x: [...xaxis.range], y: [...yaxis.range]}};
        }}"""
        )

    def _at(self, selector, across, down):
        box = self.page.locator(f"{GRAPH} {selector}").first.bounding_box()
        return box["x"] + box["width"] * across, box["y"] + box["height"] * down

    def double_click(self, selector=".nsewdrag"):
        # In the plot, clear of every mark: a click near one opens its run.
        spot = (
            self.page.evaluate(CLEAR_SPOT)
            if selector == ".nsewdrag"
            else self._at(selector, 0.5, 0.5)
        )
        self.page.mouse.dblclick(*spot)
        # plotly.js miscounts a double-click that follows another within
        # about half a second.
        self.settle(750)

    def drag(self, start, end, selector=".nsewdrag"):
        self.page.mouse.move(*self._at(selector, *start))
        self.page.mouse.down()
        self.page.mouse.move(*self._at(selector, *end), steps=5)
        self.page.mouse.up()
        self.settle()

    def zoom_x(self, start, end):
        """Zoom to a share of the plot's width, as a level drag across it does."""
        self.drag((start, 0.5), (end, 0.505))

    def show_x(self, start, end):
        """Zoom to an exact stretch of the x axis, as plotly.js applies a drag's."""
        self.page.evaluate(
            f"""([start, end]) => window.Plotly.relayout(
                document.querySelector('{GRAPH}'),
                {{'xaxis.range[0]': start, 'xaxis.range[1]': end}})""",
            [start, end],
        )
        self.settle()

    def toolbar(self, value):
        self.page.mouse.move(*self._at(".nsewdrag", 0.5, 0.5))
        self.page.locator(f"{GRAPH} .modebar-btn[data-val={value}]").click()
        self.settle()

    def legend(self, name):
        self.page.locator(f"{GRAPH} .legend .traces", has_text=name).first.locator(
            ".legendtoggle"
        ).click()
        # plotly.js holds a legend click for its double-click window.
        self.page.wait_for_timeout(400)
        self.settle()

    def marks(self, name):
        """Return each mark of a trace: its run's id and its center on the page."""
        return self.page.evaluate(
            """name => {
            const gd = document.querySelector('#run-history-graph .js-plotly-plot');
            const group = [...gd.querySelectorAll('.trace.scatter')]
                .find(group => group.__data__?.[0]?.trace.name === name);
            return [...group?.querySelectorAll('.points .point') ?? []].map(point => {
                const box = point.getBoundingClientRect();
                return {id: point.__data__.id, x: box.x + box.width / 2,
                        y: box.y + box.height / 2,
                        fill: getComputedStyle(point).fill};
            });
        }""",
            name,
        )


@pytest.fixture
def open_chart(fit_browser, fit_server):
    """Return a function that opens the page with the switch on or off."""
    contexts = []

    def open_page(scenario=ONE, *, on=True, playlist=None, **viewport):
        context = fit_browser.new_context(
            viewport={"width": 1960, "height": 1080, **viewport}
        )
        contexts.append(context)
        context.route(
            "**/*",
            lambda route: (
                route.continue_()
                if route.request.url.startswith(fit_server.origin + "/")
                else route.abort()
            ),
        )
        if on:
            # As the browser remembers the switch, unless it already does.
            context.add_init_script(
                f"localStorage.getItem('_dash_persistence.{SWITCH}.checked.true') ?? "
                f"localStorage.setItem('_dash_persistence.{SWITCH}.checked.true', "
                "'[true,false]')"
            )
        page = context.new_page()
        page.set_default_timeout(15_000)
        page.on("pageerror", lambda error: print("BROWSER ERROR:", error))
        chart = _Chart(page, fit_server.origin)
        chart.open(scenario, playlist)
        return chart

    yield open_page
    for context in contexts:
        context.close()


def test_double_click_and_the_toolbar_move_between_the_fitted_view_and_every_run(
    open_chart,
):
    chart = open_chart()
    assert chart.state() == FITTED
    opened = chart.ranges()

    chart.double_click()
    assert chart.state() == EVERY_RUN
    assert chart.ranges()["y"][0] < 50
    chart.double_click()
    assert chart.state() == FITTED
    chart.toolbar("auto")
    assert chart.state() == EVERY_RUN
    chart.toolbar("reset")
    assert chart.state() == FITTED
    assert chart.ranges() == opened


def test_a_zoom_refits_to_its_runs_and_the_x_axis_leads_back_to_the_fitted_view(
    open_chart,
):
    chart = open_chart()
    opened = chart.ranges()

    # Onto the hidden run, which is then in view like any other.
    chart.zoom_x(0.0, 0.2)
    assert chart.state() == ZOOMED
    bottom, top = chart.ranges()["y"]
    assert bottom < 50
    assert top > 200
    # Onto that run alone. Its arrow sits far higher and is no score.
    chart.show_x(0.5, 1.5)
    assert chart.state() == ZOOMED
    assert chart.ranges()["y"] == [47.5, 52.5]
    chart.double_click(".ewdrag")
    assert chart.state() == FITTED
    assert chart.ranges() == opened

    # A score range the player dragged is theirs, and the x axis leaves it.
    chart.zoom_x(0.4, 0.8)
    chart.drag((0.5, 0.5), (0.5, 0.6), ".nsdrag")
    dragged = chart.ranges()["y"]
    chart.double_click(".ewdrag")
    assert chart.state() == {**EVERY_RUN, "view": "other"}
    assert chart.ranges()["y"] == dragged
    chart.double_click()
    assert chart.state() == FITTED

    # So is one dragged with no zoom.
    chart.drag((0.5, 0.5), (0.5, 0.6), ".nsdrag")
    assert chart.state() == {**EVERY_RUN, "view": "other"}


def test_a_zoom_onto_no_runs_leads_back_to_the_fitted_view_too(open_chart):
    """Such a zoom refits nothing, so the score axis is still where it was."""
    chart = open_chart()
    page = chart.page
    page.get_by_text("Score vs Time", exact=True).click()
    page.wait_for_function(
        f"document.querySelector('{GRAPH}')._fullLayout.xaxis.type === 'date'"
    )
    chart.settle()
    opened = chart.ranges()
    # The night after the first ten runs, before the typical score's line starts.
    night = page.evaluate(
        f"""() => {{
        const times = document.querySelector('{GRAPH}').data[0].x;
        const at = hours => new Date(new Date(times[9]).getTime() + hours * 3600000)
            .toISOString();
        return [at(6), at(12)];
    }}"""
    )

    chart.double_click()
    every_run = chart.ranges()["y"]
    chart.show_x(*night)
    assert chart.state() == ZOOMED
    assert chart.ranges()["y"] == every_run
    chart.double_click(".ewdrag")
    assert chart.state() == FITTED
    assert chart.ranges() == opened

    # A score range the player dragged is still theirs.
    chart.double_click()
    chart.drag((0.5, 0.5), (0.5, 0.6), ".nsdrag")
    dragged = chart.ranges()["y"]
    chart.show_x(*night)
    chart.double_click(".ewdrag")
    assert chart.state() == {**EVERY_RUN, "view": "other"}
    assert chart.ranges()["y"] == dragged


def test_a_zoom_that_lands_on_the_fitted_range_leads_back_once(open_chart):
    """The refit pads as the fit does, so the two ranges can be the same.

    The x axis's double-click then found the score axis already where it was
    going, and sent it there again after every answer, without end.
    """
    chart = open_chart()
    opened = chart.ranges()
    # Somewhere else first: a refit that changes nothing leaves no trace of
    # itself, and only a refit's own range is taken back.
    chart.show_x(20.5, 23.5)
    assert chart.ranges()["y"] != opened["y"]
    chart.show_x(1.5, opened["x"][1])
    assert chart.state() == ZOOMED
    assert chart.ranges()["y"] == opened["y"]
    chart.page.evaluate(
        f"""() => {{
        const gd = document.querySelector('{GRAPH}');
        window.relayouts = 0;
        gd.on('plotly_relayout', () => {{
            window.relayouts += 1;
            // So that a loop fails this test and doesn't hang it.
            if (window.relayouts > 20) gd.removeAllListeners('plotly_relayout');
        }});
    }}"""
    )

    chart.double_click(".ewdrag")

    assert chart.page.evaluate("window.relayouts") == 1
    assert chart.state() == FITTED


def test_the_arrows_and_note_follow_the_run_points_and_the_view_stays(open_chart):
    chart = open_chart()
    opened = chart.ranges()["y"]

    chart.legend("Middle 80%")
    assert chart.state() == FITTED
    chart.legend("Run data point")
    hidden = {"view": "fitted", "arrows": "legendonly", "note": False}
    assert chart.state() == hidden
    assert chart.ranges()["y"] == opened
    # Out and back must not bring the arrows back without the points.
    chart.double_click()
    assert chart.state() == EVERY_RUN
    chart.double_click()
    assert chart.state() == hidden
    chart.legend("Run data point")
    assert chart.state() == FITTED


@pytest.mark.parametrize("mode", ["Score vs Run", "Score vs Time"])
def test_an_arrow_hovers_links_and_opens_its_run_as_a_run_point_does(open_chart, mode):
    chart = open_chart()
    page = chart.page
    if mode == "Score vs Time":
        page.get_by_text(mode, exact=True).click()
        page.wait_for_function(
            f"document.querySelector('{GRAPH}')._fullLayout.xaxis.type === 'date'"
        )
        chart.settle()
    assert chart.state() == FITTED
    page.get_by_role("button", name="Expand all", exact=True).click()
    (arrow,) = chart.marks("Runs below the view")
    row = f"#run-history-list-grid .ag-row[row-id='r:{arrow['id']}']"
    cell = page.locator(f"{row} .ag-cell[col-id='score']")
    page.evaluate(
        """id => {
        const api = window.runHistoryList.api;
        api.ensureNodeVisible(api.getRowNode(id));
    }""",
        f"r:{arrow['id']}",
    )
    # Scrolled now, because the end of a scroll arrives late and clears a hover.
    cell.scroll_into_view_if_needed()
    chart.settle()

    page.mouse.move(arrow["x"], arrow["y"])
    tooltip = page.locator("#run-history-graph .hoverlayer .hovertext")
    playwright.expect(tooltip).to_contain_text("Score: 50")
    playwright.expect(page.locator(f"{row}.run-list-row-linked")).to_have_count(1)

    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(0)
    cell.hover()
    # The run's own point is under the view, and is marked there with it.
    playwright.expect(page.locator(".run-history-point-linked")).to_have_count(2)

    page.mouse.move(arrow["x"], arrow["y"])
    playwright.expect(tooltip).to_have_count(1)
    page.mouse.click(arrow["x"], arrow["y"])
    viewer = page.locator("#run-history-run-viewer-body")
    playwright.expect(viewer.get_by_text("50", exact=True).first).to_be_visible()


def test_two_hidden_runs_have_an_arrow_each(open_chart):
    chart = open_chart(TWO)
    page = chart.page
    page.locator("input[value='Last 100 runs']").click()
    page.get_by_role("option", name="All runs", exact=True).click()
    page.wait_for_function(
        f"document.querySelector('{GRAPH}').data[0].ids.length === 120"
    )
    chart.settle()

    assert chart.state() == FITTED
    note = page.locator(f"{GRAPH} .annotation-text", has_text="below this view")
    playwright.expect(note).to_have_text(
        "2 runs are below this view. Double-click the chart to see them."
    )
    first, second = chart.marks("Runs below the view")
    assert first["x"] < second["x"]
    for arrow, score in ((first, "50"), (second, "60")):
        page.mouse.move(arrow["x"], arrow["y"])
        tooltip = page.locator("#run-history-graph .hoverlayer .hovertext")
        playwright.expect(tooltip).to_contain_text(f"Score: {score}")
    chart.double_click()
    assert chart.state() == EVERY_RUN


def test_two_hidden_runs_of_one_second_share_a_place_and_both_count(open_chart):
    """The hover and the click name the same one. Every run in view shows both."""
    chart = open_chart(TOGETHER, on=True)
    page = chart.page
    page.get_by_text("Score vs Time", exact=True).click()
    page.wait_for_function(
        f"document.querySelector('{GRAPH}')._fullLayout.xaxis.type === 'date'"
    )
    chart.settle()

    assert chart.state() == FITTED
    note = page.locator(f"{GRAPH} .annotation-text", has_text="below this view")
    playwright.expect(note).to_contain_text("2 runs are below this view.")
    first, second = chart.marks("Runs below the view")
    assert (first["x"], first["y"]) == (second["x"], second["y"])
    assert first["id"] != second["id"]
    page.mouse.move(first["x"], first["y"])
    tooltip = page.locator("#run-history-graph .hoverlayer .hovertext")
    playwright.expect(tooltip).to_have_count(1)
    named = tooltip.text_content()
    page.mouse.click(first["x"], first["y"])
    viewer = page.locator("#run-history-run-viewer-body")
    score = "50" if "Score: 50" in named else "60"
    playwright.expect(viewer.get_by_text(score, exact=True).first).to_be_visible()
    page.keyboard.press("Escape")
    chart.settle()

    chart.double_click()
    assert chart.state() == EVERY_RUN
    points = {mark["id"]: mark for mark in chart.marks("Run data point")}
    assert points[first["id"]]["y"] != points[second["id"]]["y"]


def test_a_run_on_another_scenario_leaves_every_view_alone(open_chart, fit_server):
    chart = open_chart()
    page = chart.page
    page.locator("#run-history-follow-switch").evaluate("control => control.click()")
    for hour, (reach, expected) in enumerate(
        (
            (lambda: None, FITTED),
            (chart.double_click, EVERY_RUN),
            (lambda: chart.zoom_x(0.3, 0.7), ZOOMED),
        )
    ):
        reach()
        before = chart.ranges()
        assert chart.state() == expected
        ended = datetime.now().replace(microsecond=0) + timedelta(hours=hour)
        _write_run(fit_server.stats, OTHER, 210, ended)
        page.wait_for_function(
            """stamp => (window.dash_component_api.getLayout('run-history-run-landed')
                ?.props.data ?? '').includes(stamp)""",
            arg=f"{ended:%Y.%m.%d-%H.%M.%S}",
        )
        chart.settle()
        assert chart.state() == expected
        assert chart.ranges() == before


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_arrows_take_the_run_points_color_and_a_restyle_opens_fitted_again(
    open_chart, scheme
):
    chart = open_chart()
    page = chart.page
    if page.locator("html").get_attribute("data-mantine-color-scheme") != scheme:
        page.get_by_label("Switch between light and dark mode", exact=True).click()
        chart.settle()

    def fills():
        return [
            {mark["fill"] for mark in chart.marks(name)}
            for name in ("Run data point", "Runs below the view")
        ]

    points, arrows = fills()
    assert (
        points
        == arrows
        == {"rgb(34, 139, 230)" if scheme == "light" else "rgb(25, 113, 194)"}
    )

    chart.double_click()
    page.evaluate(
        "() => dash_clientside.set_props('run-history-point-color', {value: '#f03e3e'})"
    )
    chart.settle()

    assert chart.state() == FITTED
    points, arrows = fills()
    assert points == arrows == {"rgb(240, 62, 62)"}


def test_the_two_notes_stack_under_the_axis_title_on_a_narrow_plot(open_chart):
    chart = open_chart(ONE, playlist=LADDER, width=1536, height=864)
    page = chart.page
    page.get_by_role("button", name="Chart options", exact=True).click()
    page.locator("#run-history-accuracy-targets-switch").evaluate(
        "control => control.click()"
    )
    texts = page.locator(f"{GRAPH} .annotation-text")
    playwright.expect(texts.filter(has_text="accuracy targets")).to_have_count(1)
    chart.settle()

    assert chart.state() == FITTED
    boxes = page.evaluate(
        f"""() => {{
        const graph = document.querySelector('{GRAPH}');
        const box = element => element.getBoundingClientRect().toJSON();
        const notes = [...graph.querySelectorAll('.annotation-text')]
            .filter(text => /below this view|accuracy targets/.test(text.textContent));
        return {{graph: box(graph), title: box(graph.querySelector('.xtitle')),
                 plot: box(graph.querySelector('.nsewdrag')), notes: notes.map(box)}};
    }}"""
    )
    accuracy, below = boxes["notes"]
    assert boxes["plot"]["width"] < 500
    assert boxes["title"]["bottom"] <= below["top"] + 1
    assert below["bottom"] <= accuracy["top"] + 1
    assert accuracy["bottom"] <= boxes["graph"]["bottom"]
    assert below["left"] >= boxes["graph"]["left"]
    assert below["right"] <= boxes["graph"]["right"]


def test_the_switch_is_remembered_and_off_is_the_plain_chart(open_chart):
    """What the fit told plotly goes with it, on this chart and on the next."""
    plain = {"view": "every run", "arrows": None, "note": None}
    first_view = f"""() => {{
        const axis = document.querySelector('{GRAPH}')._fullLayout.yaxis;
        return [axis._rangeInitial0, axis._rangeInitial1, axis._autorangeInitial]
            .map(value => value === undefined);
    }}"""
    chart = open_chart(on=False)
    page = chart.page
    today = chart.ranges()
    assert chart.state() == plain
    assert page.evaluate(first_view) == [True, True, True]

    def flip():
        page.locator(f"#{SWITCH}").evaluate("control => control.click()")
        page.wait_for_timeout(300)
        chart.settle()

    flip()
    assert chart.state() == FITTED
    assert page.evaluate(first_view) == [False, False, False]
    page.reload()
    chart.wait_for(ONE)
    assert chart.state() == FITTED

    # A chart with no fit, reached from one that had it.
    chart.select(LEVEL)
    assert chart.state() == plain
    assert page.evaluate(first_view) == [True, True, True]
    chart.zoom_x(0.2, 0.6)
    chart.double_click()
    assert chart.state() == plain

    chart.select(ONE)
    assert chart.state() == FITTED
    flip()
    assert chart.state() == plain
    assert chart.ranges() == today
    chart.double_click()
    assert chart.state() == plain
    assert chart.ranges() == today
