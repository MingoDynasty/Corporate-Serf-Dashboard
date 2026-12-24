"""Exercise the list, its linked hover and the threshold on the real page.

Install the screenshots dependency group to run these browser regressions.
"""

import json
import os
import re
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
SCENARIO = "Hover sample"
GRID = "#run-history-list-grid"


@pytest.fixture(scope="module")
def hover_server(tmp_path_factory):
    state = tmp_path_factory.mktemp("hover-app")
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
    for day in range(34):
        for minute, scenario, bonus in (
            (0, SCENARIO, 0),
            (2, "Other hover sample", 3),
            (4, SCENARIO, 10),
            # Exercise the latest-run ring and PB star on the same run.
            (6, SCENARIO, 15 if day == 33 else 5),
        ):
            ended = noon - timedelta(days=34 - day) + timedelta(minutes=minute)
            name = f"{scenario} - Challenge - {ended:%Y.%m.%d-%H.%M.%S} Stats.csv"
            (stats / name).write_text(
                f"Score:,{100 + day * 2 + bonus}\nScenario:,{scenario}\n"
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
                pytest.fail("The isolated hover app did not start.")
            yield origin
        finally:
            process.terminate()
            process.wait(timeout=15)


@pytest.fixture(scope="module")
def hover_browser():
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
def hover_page(hover_browser, hover_server):
    context = hover_browser.new_context(viewport={"width": 1960, "height": 1080})
    context.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(hover_server + "/")
            else route.abort()
        ),
    )
    page = context.new_page()
    page.on("pageerror", lambda error: print("BROWSER ERROR:", error))
    page.goto(hover_server + "/run-history?scenario=Hover%20sample")
    # The reload dates from Dash's first-request pages race, fixed in dash
    # 4.5.0 (decision log, 2026-10-29).
    page.reload()
    wait_for_history(page)
    yield page
    context.close()


def wait_for_history(page):
    page.wait_for_load_state("networkidle")
    page.evaluate("document.fonts.ready")
    page.wait_for_function("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        const api = window.runHistoryList?.api;
        return graph?.data?.[0]?.ids?.length && api && !api.isDestroyed()
            && api.getDisplayedRowCount() > 0
            && document.querySelector('#run-history-graph .points .point')
            && Math.abs(graph._fullLayout.width - graph.getBoundingClientRect().width) < 2;
    }""")

    wait_for_chart_quiet(page)


@pytest.mark.parametrize(
    ("view", "label"),
    [
        ("This scenario", "A new PB for this scenario was set in this session."),
        ("All scenarios", "A new PB was set in this session."),
    ],
)
@pytest.mark.parametrize("figures", [False, True])
def test_session_stars_keep_their_view_label_and_unstarred_alignment(
    hover_page, view, label, figures
):
    page = hover_page
    if view == "All scenarios":
        page.get_by_text(view, exact=True).click()
        page.wait_for_function("() => window.runHistoryList.view === 'all'")
    if page.get_by_role("button", name="Expand all", exact=True).count():
        page.get_by_role("button", name="Expand all", exact=True).click()
    page.get_by_role("button", name="Collapse all", exact=True).click()
    if figures:
        page.get_by_role("button", name="Columns", exact=True).click()
        page.get_by_text("Median and best", exact=True).click()
        page.keyboard.press("Escape")
        page.wait_for_function("() => window.runHistoryList.figures === true")

    # Give the renderer both mark states without coupling this check to the
    # sample history's PB progression, which the model tests cover separately.
    page.evaluate("""() => {
        const api = window.runHistoryList.api;
        const sessions = [];
        api.forEachNode(node => {
            if (node.data.kind === 'session') sessions.push(node.data);
        });
        api.applyTransaction({update: sessions.slice(0, 2).map((row, index) => ({
            ...row, new_pb: index === 0,
        }))});
    }""")
    sessions = page.locator(f"{GRID} .ag-body-viewport .run-list-session")
    starred = sessions.nth(0)
    unstarred = sessions.nth(1)
    playwright.expect(starred.get_by_role("img", name=label, exact=True)).to_have_count(
        1
    )
    playwright.expect(starred.locator(".run-list-star")).to_have_attribute(
        "title", label
    )
    playwright.expect(unstarred.locator(".run-list-star")).to_have_count(0)
    for row in (starred, unstarred):
        slot = row.locator(".run-list-session-star")
        playwright.expect(slot).to_have_count(1)
        assert slot.evaluate("slot => slot.getBoundingClientRect().width") > 0
    if view == "This scenario":
        count_ends = [
            row.locator(".run-list-count").evaluate(
                "count => count.getBoundingClientRect().right"
            )
            for row in (starred, unstarred)
        ]
        assert abs(count_ends[0] - count_ends[1]) < 1


def wait_for_chart_quiet(page):
    # Settling redraws clear hover by contract, so the first markers are not
    # enough to start a pointer assertion. Restart the quiet interval on each draw.
    page.evaluate("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        if (!graph.__hoverTestQuietListener) {
            graph.__hoverTestQuietListener = true;
            graph.on('plotly_afterplot', () => {
                graph.__hoverTestLastPlot = performance.now();
            });
        }
        graph.__hoverTestLastPlot = performance.now();
    }""")
    page.wait_for_function("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        return graph && performance.now() - graph.__hoverTestLastPlot >= 500;
    }""")


def run_rows(page):
    return page.evaluate("""() => {
        const rows = [];
        window.runHistoryList.api.forEachNode(node => {
            if (node.data.kind === 'run') rows.push({
                ...node.data, displayed: node.displayed
            });
        });
        return rows;
    }""")


def linked_rows(page):
    return page.evaluate("""() => [...new Set([...document.querySelectorAll(
        '#run-history-list-grid .run-list-row-linked'
    )].map(row => row.closest('.ag-row').getAttribute('row-id')))]""")


def hover_point(page, row, *, star=False):
    position = page.evaluate(
        """({id, star}) => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        for (const group of graph.querySelectorAll('.trace.scatter')) {
            const trace = group.__data__?.[0]?.trace;
            if (star ? trace?.marker?.symbol !== 'star'
                : trace?.name !== 'Run data point') continue;
            const point = [...group.querySelectorAll('.points .point')]
                .find(point => point.__data__.id === id);
            if (point) {
                const box = point.getBoundingClientRect();
                return {x: box.x + box.width / 2, y: box.y + box.height / 2};
            }
        }
        return null;
    }""",
        {"id": row["id"][2:], "star": star},
    )
    assert position is not None, f"Missing chart marker for {row['id']}"
    page.mouse.move(position["x"], position["y"])


def list_snapshot(page):
    return page.evaluate("""() => ({
        open: [...window.runHistoryList.views[window.runHistoryList.view].open].sort(),
        scroll: document.querySelector(
            '#run-history-list-grid .ag-body-viewport').scrollTop,
        limit: window.runHistoryList.sessionLimit,
        view: window.runHistoryList.view,
        focus: document.activeElement?.closest('.ag-row')?.getAttribute('row-id'),
        x: document.querySelector('#run-history-graph .js-plotly-plot')._fullLayout.xaxis.range,
        y: document.querySelector('#run-history-graph .js-plotly-plot')._fullLayout.yaxis.range,
    })""")


@pytest.mark.parametrize(
    "mode", ["Score vs Run", "Score vs Time", "Score vs Sensitivity"]
)
def test_chart_hover_links_the_exact_visible_run_without_requests_or_movement(
    hover_page,
    mode,
):
    page = hover_page
    page.get_by_text(mode, exact=True).click()
    title = {
        "Score vs Run": "Run",
        "Score vs Time": "Date",
        "Score vs Sensitivity": "Sensitivity",
    }[mode]
    page.wait_for_function(
        "title => document.querySelector('#run-history-graph .js-plotly-plot')._fullLayout.xaxis.title.text === title",
        arg=title,
    )
    wait_for_chart_quiet(page)
    row = next(row for row in run_rows(page) if row["displayed"])
    before = list_snapshot(page)
    requests = []
    page.on(
        "request",
        lambda request: (
            requests.append(request.post_data_json)
            if "_dash-update-component" in request.url
            else None
        ),
    )
    hover_point(page, row)
    playwright.expect(page.locator(".ag-row.run-list-row-linked")).to_have_count(1)
    tooltip = page.locator("#run-history-graph .hoverlayer .hovertext")
    playwright.expect(tooltip).to_contain_text(f"Score: {row['score']}")
    total = sum(run["sid"] == row["sid"] for run in run_rows(page))
    session_name = page.evaluate(
        """sid => {
            const api = window.runHistoryList.api;
            const session = api.getRowNode(sid)?.data ?? api.getPinnedTopRow(0)?.data;
            return session?.id === sid ? session.name : null;
        }""",
        row["sid"],
    )
    assert session_name is not None
    playwright.expect(tooltip).to_contain_text(
        f"Session: {session_name} · run {row['n']} of {total}"
    )
    playwright.expect(tooltip).not_to_contain_text("Accuracy")
    playwright.expect(tooltip).to_contain_text(
        "Sensitivity: 40.8 cm/360 (0.2 Valorant at 1600 DPI)"
    )
    if mode == "Score vs Run":
        playwright.expect(tooltip).to_contain_text("Latest run")
    else:
        playwright.expect(tooltip).not_to_contain_text("Latest run")
        playwright.expect(tooltip).not_to_contain_text("run ago")
        playwright.expect(tooltip).not_to_contain_text("runs ago")
    lines = tooltip.locator("text.nums > tspan.line").all_text_contents()
    assert len(lines) == 4
    assert all(line.strip() for line in lines)
    assert linked_rows(page) == [row["id"]]
    assert list_snapshot(page) == before
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(0)
    # Periodic polling may run during a hover; it is independent of the pointer.
    assert all(
        all(prop.endswith(".n_intervals") for prop in request.get("changedPropIds", []))
        for request in requests
    )


@pytest.mark.parametrize("view", ["scenario", "all"])
def test_original_sensitivity_is_available_on_the_list_cell(hover_page, view):
    page = hover_page
    if view == "all":
        page.get_by_text("All scenarios", exact=True).click()
        page.wait_for_function("window.runHistoryList.view === 'all'")
    row = next(row for row in run_rows(page) if row["displayed"])
    cell = page.locator(f'{GRID} .ag-row[row-id="{row["id"]}"] .ag-cell[col-id="sens"]')
    playwright.expect(cell).to_have_text("40.8 cm/360")
    playwright.expect(cell).to_have_attribute(
        "title", "40.8 cm/360 (0.2 Valorant at 1600 DPI)"
    )


def test_a_capped_list_keeps_long_run_numbers_and_times_whole(hover_page):
    """A list the chart's floor caps scrolls sideways before # and Time narrow.

    Every optional column needs more than a 1280px window leaves the list.
    The columns that share the list's spare room never go under their own
    widths, which fit a third digit beside the number's indent and an hour of
    two digits with AM or PM, and neither cell has a tooltip to recover a cut.
    """
    page = hover_page
    page.set_viewport_size({"width": 1280, "height": 1080})
    page.get_by_role("button", name="Columns", exact=True).click()
    for name in ("Shots Fired", "Reloads", "FOV", "Avg FPS"):
        page.get_by_role("checkbox", name=name, exact=True).check()
    page.keyboard.press("Escape")
    page.wait_for_function(
        "() => window.runHistoryList.api.getAllDisplayedColumns().length === 10"
    )
    row = next(row for row in run_rows(page) if row["displayed"])
    page.evaluate(
        """id => {
        const api = window.runHistoryList.api;
        const data = api.getRowNode(id).data;
        api.applyTransaction({update: [{...data, n: 113, time: '11:56 AM'}]});
    }""",
        row["id"],
    )
    page.wait_for_function(
        """grid => {
        const list = document.querySelector(grid);
        const need = getComputedStyle(list).getPropertyValue('--run-history-list-need');
        return parseFloat(need) > list.getBoundingClientRect().width;
    }""",
        arg=GRID,
    )
    for column, text in (("n", "113"), ("time", "11:56 AM")):
        cell = page.locator(
            f'{GRID} .ag-row[row-id="{row["id"]}"] .ag-cell[col-id="{column}"]'
        )
        playwright.expect(cell).to_have_text(text)
        assert cell.evaluate("cell => cell.scrollWidth <= cell.clientWidth"), column


def test_four_line_tooltip_fits_the_narrow_chart_with_options_open(hover_page):
    page = hover_page
    page.set_viewport_size({"width": 1600, "height": 1000})
    page.get_by_role("button", name="Chart options", exact=True).click()
    wait_for_history(page)
    row = next(row for row in run_rows(page) if row["displayed"])
    hover_point(page, row)
    tooltip = page.locator("#run-history-graph .hoverlayer .hovertext")
    playwright.expect(tooltip).to_contain_text("(0.2 Valorant at 1600 DPI)")
    boxes = page.evaluate("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        const tooltip = graph.querySelector('.hoverlayer .hovertext');
        return {graph: graph.getBoundingClientRect().toJSON(),
                tooltip: tooltip.getBoundingClientRect().toJSON()};
    }""")
    graph, tip = boxes["graph"], boxes["tooltip"]
    assert tip["left"] >= graph["left"] - 1, boxes
    assert tip["right"] <= graph["right"] + 1, boxes
    assert tip["top"] >= graph["top"] - 1, boxes
    assert tip["bottom"] <= graph["bottom"] + 1, boxes


THRESHOLD_FIELD = "#run-history-score-threshold-percentage"
# What a change of the percentage builds again: the chart, the run list and the
# latest-run card, each named by one of its callback's outputs.
THRESHOLD_BUILDS = {
    "run-history-cached-plot.data",
    "run-history-list-model.data",
    "run-history-card-body.children",
}


def _open_chart_options(page):
    page.get_by_role("button", name="Chart options", exact=True).click()
    page.locator(THRESHOLD_FIELD).wait_for()


def _record_sent_thresholds(page):
    """Collect what the server is sent of the percentage, by the callback sent it."""
    sent = []

    def record(request):
        if "_dash-update-component" not in request.url:
            return
        body = request.post_data_json
        sent.extend(
            (
                next(
                    (name for name in THRESHOLD_BUILDS if name in body["output"]),
                    body["output"],
                ),
                prop.get("value"),
            )
            for prop in body["inputs"]
            if isinstance(prop, dict) and f"#{prop['id']}" == THRESHOLD_FIELD
        )

    page.on("request", record)
    return sent


def _expect_threshold(page, field, line):
    """Check the field's text and the score the chart's line is drawn at."""
    playwright.expect(page.locator(THRESHOLD_FIELD)).to_have_value(field)
    label = page.locator("#run-history-graph .annotation-text", has_text="threshold")
    if line is None:
        playwright.expect(label).to_have_count(0)
    else:
        playwright.expect(label).to_have_text(f"Score threshold ({line})")


@pytest.mark.parametrize(
    ("typed", "leave", "field", "line"),
    [
        # The sample's PB is 181.
        ("9500", "Enter", "200", "362.00"),
        ("9500", "Tab", "200", "362.00"),
        # Mantine sends a number this long as text.
        ("99999999999999999999", "Enter", "200", "362.00"),
        ("0", "Enter", "1", "1.81"),
        ("90", "Tab", "90", "162.90"),
        ("", "Tab", "", None),
    ],
)
def test_the_threshold_percentage_is_held_to_its_range(
    hover_page, typed, leave, field, line
):
    """The field, the chart and the server agree, and still do after a reload."""
    page = hover_page
    _open_chart_options(page)
    sent = _record_sent_thresholds(page)
    box = page.locator(THRESHOLD_FIELD)
    box.press("Control+a")
    box.press("Delete")
    box.press_sequentially(typed)
    box.press(leave)

    _expect_threshold(page, field, line)
    wait_for_history(page)
    value = int(field) if field else ""
    assert sorted(sent) == sorted((build, value) for build in THRESHOLD_BUILDS)

    sent.clear()
    page.reload()
    wait_for_history(page)
    _open_chart_options(page)
    _expect_threshold(page, field, line)
    assert set(sent) == {(build, value) for build in THRESHOLD_BUILDS}


def test_a_run_opened_from_the_threshold_field_is_judged_in_its_range(hover_page):
    """The Run Viewer reads the field as State, which no callback holds back.

    A click on a run while the field has focus sends the viewer what was typed.
    A 0 used to read as an empty field there, and drew no badge.
    """
    page = hover_page
    _open_chart_options(page)
    # A new PB shows its own badge whatever the threshold is.
    row = next(row for row in run_rows(page) if row["displayed"] and not row["new_pb"])
    box = page.locator(THRESHOLD_FIELD)
    box.press("Control+a")
    box.press_sequentially("0")
    page.locator(f"{GRID} [row-id='{row['id']}'] [col-id='time']").click()

    viewer = page.locator("#run-history-run-viewer-body")
    playwright.expect(
        viewer.get_by_text("Threshold passed", exact=True)
    ).to_be_visible()


def test_a_threshold_percentage_stored_before_the_maximum_is_capped(hover_page):
    page = hover_page
    page.evaluate(
        "id => localStorage.setItem("
        "`_dash_persistence.${id}.value.true`, JSON.stringify([9500, 95]))",
        THRESHOLD_FIELD[1:],
    )
    sent = _record_sent_thresholds(page)
    page.reload()
    wait_for_history(page)
    _open_chart_options(page)

    _expect_threshold(page, "200", "362.00")
    assert set(sent) == {(build, 200) for build in THRESHOLD_BUILDS}


def test_collapsed_run_highlights_its_pinned_session_without_opening_it(hover_page):
    page = hover_page
    row = next(row for row in run_rows(page) if row["displayed"])
    toggle = page.locator(f'{GRID} .ag-floating-top button[data-part="toggle"]')
    toggle.click()
    playwright.expect(toggle).to_have_attribute("aria-expanded", "false")
    page.wait_for_function(
        "id => !window.runHistoryList.api.getRowNode(id).displayed", arg=row["id"]
    )
    before = list_snapshot(page)
    hover_point(page, row)
    playwright.expect(
        page.locator(".run-list-session.run-list-row-linked")
    ).to_have_count(1)
    assert linked_rows(page) == [row["sid"]]
    assert list_snapshot(page) == before
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(0)


@pytest.mark.parametrize(
    ("scheme", "outline"),
    [("light", "rgb(134, 46, 156)"), ("dark", "rgb(229, 153, 247)")],
)
def test_list_hover_emphasizes_its_marker_and_clears_when_leaving(
    hover_page, scheme, outline
):
    page = hover_page
    if page.locator("html").get_attribute("data-mantine-color-scheme") != scheme:
        page.get_by_label("Switch between light and dark mode", exact=True).click()
    playwright.expect(page.locator("html")).to_have_attribute(
        "data-mantine-color-scheme", scheme
    )
    wait_for_history(page)
    row = next(row for row in run_rows(page) if row["displayed"])
    before = list_snapshot(page)
    page.locator(
        f'{GRID} .ag-row[row-id="{row["id"]}"] .ag-cell[col-id="score"]'
    ).hover()
    playwright.expect(page.locator(".run-history-point-linked")).not_to_have_count(0)
    ids = page.locator(".run-history-point-linked").evaluate_all(
        "points => [...new Set(points.map(point => point.__data__.id))]"
    )
    assert ids == [row["id"][2:]]
    playwright.expect(page.locator(".run-history-point-linked").first).to_have_css(
        "stroke", outline
    )
    dot = page.locator(".run-history-point-linked:not(.run-history-point-star)")
    playwright.expect(dot).to_have_count(1)
    playwright.expect(dot).to_have_css(
        "stroke-width", "8px" if scheme == "light" else "2px"
    )
    playwright.expect(dot).to_have_css(
        "paint-order", "stroke" if scheme == "light" else "normal"
    )
    glow = "2px" if scheme == "light" else "1px"
    playwright.expect(dot).to_have_css(
        "filter", f"drop-shadow({outline} 0px 0px {glow})"
    )
    assert list_snapshot(page) == before
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-history-point-linked")).to_have_count(0)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_star_hover_still_links_when_ordinary_dots_are_hidden(hover_page, scheme):
    page = hover_page
    if page.locator("html").get_attribute("data-mantine-color-scheme") != scheme:
        page.get_by_label("Switch between light and dark mode", exact=True).click()
    playwright.expect(page.locator("html")).to_have_attribute(
        "data-mantine-color-scheme", scheme
    )
    wait_for_history(page)
    row = next(row for row in run_rows(page) if row["displayed"] and row["new_pb"])
    page.evaluate("""() => {
        const gd = document.querySelector('#run-history-graph .js-plotly-plot');
        return Plotly.restyle(gd, {visible: 'legendonly'}, [0]);
    }""")
    wait_for_chart_quiet(page)
    hover_point(page, row, star=True)
    playwright.expect(page.locator(".ag-row.run-list-row-linked")).to_have_count(1)
    assert linked_rows(page) == [row["id"]]
    playwright.expect(page.locator(".hoverlayer")).to_contain_text(row["score"])
    star = page.locator(".run-history-point-star.run-history-point-linked")
    playwright.expect(star).to_have_count(1)
    playwright.expect(star).to_have_css("fill", "rgb(250, 176, 5)")
    playwright.expect(star).to_have_css("paint-order", "stroke")
    playwright.expect(star).to_have_css("stroke-width", "4px")
    outline = "rgb(134, 46, 156)" if scheme == "light" else "rgb(229, 153, 247)"
    playwright.expect(star).to_have_css("stroke", outline)
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-history-point-linked")).to_have_count(0)


def test_star_tag_follows_symbol_after_redraw_and_trace_rename(hover_page):
    page = hover_page
    page.evaluate("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        const index = graph.data.findIndex(trace => trace.marker?.symbol === 'star');
        return Plotly.restyle(graph, {'marker.symbol': 'circle'}, [index]);
    }""")
    wait_for_chart_quiet(page)
    playwright.expect(page.locator(".run-history-point-star")).to_have_count(0)
    page.evaluate("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        const index = graph.data.findIndex(trace => trace.name === 'New PB');
        return Plotly.restyle(graph, {
            name: 'Renamed PB', 'marker.symbol': 'star'
        }, [index]);
    }""")
    wait_for_chart_quiet(page)
    row = next(row for row in run_rows(page) if row["displayed"] and row["new_pb"])
    hover_point(page, row, star=True)
    playwright.expect(
        page.locator(".run-history-point-star.run-history-point-linked")
    ).to_have_count(1)
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-history-point-linked")).to_have_count(0)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", ["Small", "Default", "Large"])
def test_hover_preserves_the_latest_run_ring_on_a_pb(hover_page, scheme, size):
    page = hover_page
    if page.locator("html").get_attribute("data-mantine-color-scheme") != scheme:
        page.get_by_label("Switch between light and dark mode", exact=True).click()
    wait_for_history(page)
    page.get_by_role("button", name="Chart options", exact=True).click()
    page.get_by_role("radiogroup", name="Point size", exact=True).get_by_text(
        size, exact=True
    ).click()
    page.get_by_role("button", name="Chart options", exact=True).click()
    wait_for_history(page)
    row = next(row for row in run_rows(page) if row.get("latest"))
    assert row["new_pb"]
    before = list_snapshot(page)
    ring = (
        page.locator(".trace.scatter")
        .filter(has=page.locator(".points .point"))
        .evaluate_all("""groups => {
        const group = groups.find(group => group.__data__?.[0]?.trace.name === 'Latest run');
        const point = group.querySelector('.point');
        const style = getComputedStyle(point);
        return {
            d: point.getAttribute('d'), stroke: style.stroke,
            strokeWidth: style.strokeWidth, opacity: style.opacity
        };
    }""")
    )
    hover_point(page, row, star=True)
    star = page.locator(".run-history-point-star.run-history-point-linked")
    playwright.expect(star).to_have_css("fill", "rgb(250, 176, 5)")
    playwright.expect(star).to_have_css("paint-order", "stroke")
    hovered = page.evaluate("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        const star = graph.querySelector('.run-history-point-star.run-history-point-linked');
        const ringGroup = [...graph.querySelectorAll('.trace.scatter')]
            .find(group => group.__data__?.[0]?.trace.name === 'Latest run');
        const ring = ringGroup.querySelector('.point');
        const style = getComputedStyle(ring);
        return {
            d: ring.getAttribute('d'), stroke: style.stroke,
            strokeWidth: style.strokeWidth, opacity: style.opacity,
            linked: ring.classList.contains('run-history-point-linked'),
            starPosition: star.getAttribute('transform'),
            ringPosition: ring.getAttribute('transform')
        };
    }""")
    assert not hovered["linked"]
    assert hovered["starPosition"] == hovered["ringPosition"]
    assert {key: hovered[key] for key in ring} == ring
    assert list_snapshot(page) == before
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-history-point-linked")).to_have_count(0)


def test_chart_hover_does_not_load_sessions_or_scroll_to_an_offscreen_match(hover_page):
    page = hover_page
    rows = run_rows(page)
    old = rows[-1]
    page.get_by_role("button", name="Expand all", exact=True).click()
    playwright.expect(
        page.get_by_role("button", name="Collapse all", exact=True)
    ).to_be_visible()
    before = list_snapshot(page)
    hover_point(page, old)
    assert list_snapshot(page) == before
    # Runs older than the first 30 sessions remain plotted but absent from the grid.
    missing = page.evaluate("""() => {
        const gd = document.querySelector('#run-history-graph .js-plotly-plot');
        return gd.data[0].ids.find(id => !window.runHistoryList.api.getRowNode('r:' + id));
    }""")
    assert missing is not None
    hover_point(page, {"id": "r:" + missing})
    assert linked_rows(page) == []
    assert list_snapshot(page) == before


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("star", [False, True])
@pytest.mark.parametrize("collapsed", [None, "scenario", "session"])
def test_all_scenarios_hover_identifies_the_containing_visit(
    hover_page, scheme, star, collapsed
):
    page = hover_page
    if page.locator("html").get_attribute("data-mantine-color-scheme") != scheme:
        page.get_by_label("Switch between light and dark mode", exact=True).click()
    wait_for_history(page)
    page.get_by_text("All scenarios", exact=True).click()
    page.wait_for_function("window.runHistoryList.view === 'all'")
    row = next(
        row
        for row in run_rows(page)
        if row.get("sel") and row["displayed"] and (not star or row["new_pb"])
    )
    if collapsed:
        parent = row["vid"] if collapsed == "scenario" else row["sid"]
        toggle = page.locator(
            f'{GRID} .ag-row[row-id="{parent}"] button[data-part="toggle"]'
        )
        toggle.click()
        playwright.expect(toggle).to_have_attribute("aria-expanded", "false")
        page.wait_for_function(
            "id => !window.runHistoryList.api.getRowNode(id).displayed", arg=row["id"]
        )
    before = list_snapshot(page)
    hover_point(page, row, star=star)
    expected = row["sid"] if collapsed == "session" else row["id"]
    if collapsed == "scenario":
        expected = row["vid"]
        scenario = page.locator(".run-list-scenario.run-list-row-linked")
        playwright.expect(scenario).to_have_count(1)
        outline = "rgb(134, 46, 156)" if scheme == "light" else "rgb(229, 153, 247)"
        playwright.expect(scenario).to_have_css("outline-color", outline)
        assert "run-list-scenario-selected" in scenario.get_attribute("class").split()
    else:
        playwright.expect(
            page.locator(".run-list-scenario.run-list-row-linked")
        ).to_have_count(0)
    playwright.expect(page.locator(f"{GRID} .run-list-row-linked")).to_have_count(1)
    assert linked_rows(page) == [expected]
    assert list_snapshot(page) == before
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(0)
    playwright.expect(page.locator(".run-history-point-linked")).to_have_count(0)


def test_hover_distinguishes_repeated_visits_and_clears_an_unloaded_match(hover_page):
    page = hover_page
    page.get_by_text("All scenarios", exact=True).click()
    page.wait_for_function("window.runHistoryList.view === 'all'")
    rows = run_rows(page)
    first = next(row for row in rows if row.get("sel") and row["displayed"])
    second = next(
        row
        for row in rows
        if row.get("sel") and row["sid"] == first["sid"] and row["vid"] != first["vid"]
    )
    for row in (first, second):
        toggle = page.locator(
            f'{GRID} .ag-row[row-id="{row["vid"]}"] button[data-part="toggle"]'
        )
        if toggle.get_attribute("aria-expanded") == "true":
            toggle.click()
        playwright.expect(toggle).to_have_attribute("aria-expanded", "false")
    before = list_snapshot(page)
    # Matching a scenario name alone would link the wrong visit.
    for row in (first, second, first):
        hover_point(page, row)
        playwright.expect(
            page.locator(
                f'{GRID} .ag-row[row-id="{row["vid"]}"] '
                ".run-list-scenario.run-list-row-linked"
            )
        ).to_have_count(1)
        playwright.expect(page.locator(".run-list-row-linked")).to_have_count(1)
        assert linked_rows(page) == [row["vid"]]
        assert list_snapshot(page) == before
    missing = page.evaluate("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        return graph.data[0].ids.find(id => !window.runHistoryList.api.getRowNode('r:' + id));
    }""")
    assert missing is not None
    hover_point(page, {"id": "r:" + missing})
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(0)
    assert list_snapshot(page) == before


def test_expanded_offscreen_run_keeps_its_target_without_highlighting_its_header(
    hover_page,
):
    page = hover_page
    page.get_by_text("All scenarios", exact=True).click()
    page.wait_for_function("window.runHistoryList.view === 'all'")
    page.get_by_role("button", name="Expand all", exact=True).click()
    # The click returns before the rows open. A visit still closed away has no
    # row index, so scrolling to it does nothing and the grid never draws it.
    playwright.expect(
        page.get_by_role("button", name="Collapse all", exact=True)
    ).to_be_visible()
    row = next(row for row in reversed(run_rows(page)) if row.get("sel"))
    page.evaluate(
        """id => {
        const api = window.runHistoryList.api;
        api.ensureIndexVisible(api.getRowNode(id).rowIndex, 'top');
    }""",
        row["vid"],
    )
    toggle = page.locator(
        f'{GRID} .ag-row[row-id="{row["vid"]}"] button[data-part="toggle"]'
    )
    if toggle.get_attribute("aria-expanded") != "true":
        toggle.click()
    playwright.expect(toggle).to_have_attribute("aria-expanded", "true")
    # The header can already be visible while a pending bodyScroll clears hover.
    # The earlier 'top' scroll's end may still be pending, so require a new scroll.
    page.evaluate(
        """id => {
        const api = window.runHistoryList.api;
        window.__hoverTestScrollEnded = false;
        let scrolled = false;
        const onScroll = () => { scrolled = true; };
        const onScrollEnd = () => {
            if (!scrolled) return;
            api.removeEventListener('bodyScroll', onScroll);
            api.removeEventListener('bodyScrollEnd', onScrollEnd);
            window.__hoverTestScrollEnded = true;
        };
        api.addEventListener('bodyScroll', onScroll);
        api.addEventListener('bodyScrollEnd', onScrollEnd);
        api.ensureIndexVisible(api.getRowNode(id).rowIndex, 'bottom');
    }""",
        row["vid"],
    )
    page.wait_for_function("window.__hoverTestScrollEnded")
    page.wait_for_function(
        """({run, visit}) => {
        const grid = document.querySelector('#run-history-list-grid');
        const viewport = grid.querySelector('.ag-body-viewport').getBoundingClientRect();
        const rows = [...grid.querySelectorAll('.ag-row')];
        const header = rows.find(row => row.getAttribute('row-id') === visit)
            ?.querySelector('.run-list-scenario')?.getBoundingClientRect();
        const point = rows.find(row => row.getAttribute('row-id') === run)
            ?.getBoundingClientRect();
        return header && header.top >= viewport.top - 1
            && header.bottom <= viewport.bottom + 1
            && (!point || point.top >= viewport.bottom || point.bottom <= viewport.top);
    }""",
        arg={"run": row["id"], "visit": row["vid"]},
    )
    before = list_snapshot(page)
    hover_point(page, row)
    page.wait_for_function(
        "id => window.runHistoryList.linkedRow === id", arg=row["id"]
    )
    playwright.expect(
        page.locator(".run-list-scenario.run-list-row-linked")
    ).to_have_count(0)
    playwright.expect(
        page.locator(".run-list-session.run-list-row-linked")
    ).to_have_count(0)
    assert list_snapshot(page) == before
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(0)


def test_plot_redraw_and_page_remount_clear_old_highlights(hover_page, hover_server):
    page = hover_page
    row = next(row for row in run_rows(page) if row["displayed"])
    hover_point(page, row)
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(1)
    page.evaluate("""() => Plotly.restyle(document.querySelector(
        '#run-history-graph .js-plotly-plot'), {'marker.size': 10}, [0])""")
    wait_for_chart_quiet(page)
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(0)
    page.mouse.move(0, 0)
    page.goto(hover_server + "/")
    page.goto(hover_server + "/run-history?scenario=Hover%20sample")
    wait_for_history(page)
    row = next(row for row in run_rows(page) if row["displayed"])
    hover_point(page, row)
    playwright.expect(page.locator(".ag-row.run-list-row-linked")).to_have_count(1)
    assert linked_rows(page) == [row["id"]]


def test_hover_preserves_the_focused_run_cell(hover_page):
    page = hover_page
    rows = [row for row in run_rows(page) if row["displayed"]]
    cell = page.locator(
        f'{GRID} .ag-row[row-id="{rows[0]["id"]}"] .ag-cell[col-id="score"]'
    )
    # The grid can deliver the click's mouse-over/out after the chart hover.
    # Those older events must neither replace nor clear the new linked run.
    # A click opens the run in the run viewer, in the chart's place, and Esc
    # closes it and puts focus back on the row.
    cell.click()
    page.wait_for_function(
        "() => document.querySelector('.run-viewer-open .run-viewer-title')"
    )
    page.keyboard.press("Escape")
    page.wait_for_function(
        """(id) => !document.querySelector('.run-viewer-open')
            && document.activeElement?.closest('.ag-row')?.getAttribute('row-id')
                === id""",
        arg=rows[0]["id"],
    )
    wait_for_chart_quiet(page)
    before = list_snapshot(page)
    hover_point(page, rows[1])
    playwright.expect(page.locator(".ag-row.run-list-row-linked")).to_have_count(1)
    assert list_snapshot(page) == before
    assert linked_rows(page) == [rows[1]["id"]]
    page.mouse.move(0, 0)
    playwright.expect(page.locator(".run-history-point-linked")).to_have_count(0)


@pytest.mark.parametrize("view", ["This scenario", "All scenarios"])
def test_summary_hover_clears_a_previously_linked_run(hover_page, view):
    page = hover_page
    if view == "All scenarios":
        page.get_by_text(view, exact=True).click()
        page.wait_for_function("window.runHistoryList.view === 'all'")
    row = next(
        row for row in run_rows(page) if row["displayed"] and row.get("sel", True)
    )
    hover_point(page, row)
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(1)
    page.evaluate("""() => {
        const graph = document.querySelector('#run-history-graph .js-plotly-plot');
        const summary = graph.data.find(trace => trace.name === 'Typical score');
        graph.emit('plotly_hover', {points: [{data: summary, pointNumber: 0}]});
    }""")
    playwright.expect(page.locator(".run-list-row-linked")).to_have_count(0)
    playwright.expect(page.locator(".run-history-point-linked")).to_have_count(0)


@pytest.mark.parametrize(
    ("line", "readout", "described"),
    [
        (
            "#run-history-time-in-runs",
            "unknown time in 102 runs",
            [
                "Time in runs leaves out pauses, restarts, freeplay and breaks "
                "between runs.",
                "102 runs have no recorded length, so the total isn't known.",
            ],
        ),
        (
            ".run-history-card-quiet:has-text('Session: ')",
            "unknown time in 3 runs",
            [
                "3 runs on this scenario · ",
                "Time in runs leaves out pauses, restarts, freeplay and breaks "
                "between runs.",
                "3 runs have no recorded length, so the total isn't known.",
            ],
        ),
    ],
    ids=["scenario stats", "latest-run card"],
)
def test_keyboard_focus_on_a_time_in_runs_opens_and_reads_its_hover(
    hover_page, line, readout, described
):
    """The sample's stats files record no run length, so both times are unknown."""
    target = hover_page.locator(line).locator("[tabindex]")
    playwright.expect(target).to_have_count(1)
    assert shown_first(target) == readout
    expect_focus_reads_the_hover(hover_page, target, described)


# How the app words an exact time, in the browser's own locale.
EXACT_TIME = re.compile(r"\d{4}.*\d:\d{2}")


def shown_first(value):
    """Return what a value shows, which comes before the words hidden in it."""
    return value.evaluate("value => value.firstChild.textContent")


def expect_focus_reads_the_hover(page, value, described):
    """Reach a value by keyboard: its hover opens, and a screen reader hears it there.

    It hears the value first, then ``described``, which the hover also says.
    The ring is Mantine's, and not the browser's, which can't be seen on the
    dark theme. Its right side is looked for on screen, since a container that
    cuts what overflows it can hide a ring whose styles are right.
    """
    playwright.expect(value).to_be_visible()
    unfocused = right_of(page, value)
    # Reach it by keyboard, from the tab stop before it.
    value.focus()
    page.keyboard.press("Shift+Tab")
    playwright.expect(value).not_to_be_focused()
    page.keyboard.press("Tab")
    playwright.expect(value).to_be_focused()
    # By the id the box round the value names: the hovers passed on the way here
    # are still fading out.
    box = value.locator("xpath=..")
    playwright.expect(box).to_have_attribute("aria-describedby", re.compile("."))
    tooltip = page.locator(f"[id='{box.get_attribute('aria-describedby')}']")
    playwright.expect(tooltip).to_be_visible()
    seen = shown_first(value)
    heard = handed_to_a_screen_reader(page)
    assert seen
    assert heard.startswith(seen)
    for words in described:
        pattern = (
            words if isinstance(words, re.Pattern) else re.compile(re.escape(words))
        )
        playwright.expect(tooltip).to_contain_text(pattern)
        assert pattern.search(heard.removeprefix(seen)), heard
    playwright.expect(value).to_have_css("outline-style", "solid")
    playwright.expect(value).to_have_css("outline-width", "2px")
    playwright.expect(page.locator("[role=tooltip]")).to_have_count(1)
    assert right_of(page, value) != unfocused


def handed_to_a_screen_reader(page):
    """Return the focused value's words from the browser's accessibility tree.

    They have to be plain text there. NVDA says a value twice when an element
    inside it has a box of its own in this tree, as one with an ``id`` does.
    Only Chromium lets a test read the tree.
    """
    if page.context.browser.browser_type.name != "chromium":
        return page.locator(":focus").text_content()
    session = page.context.new_cdp_session(page)
    focused = session.send(
        "Runtime.evaluate", {"expression": "document.activeElement"}
    )["result"]["objectId"]
    element = session.send("DOM.describeNode", {"objectId": focused})["node"]
    nodes = session.send("Accessibility.getFullAXTree")["nodes"]
    session.detach()
    held = {node["nodeId"]: node for node in nodes}

    def inside(node):
        for child_id in node.get("childIds", []):
            child = held.get(child_id)
            if child is None or child.get("role", {}).get("value") == "InlineTextBox":
                continue
            if not child["ignored"]:
                yield child
            yield from inside(child)

    value = next(
        node
        for node in nodes
        if node.get("backendDOMNodeId") == element["backendNodeId"]
    )
    parts = list(inside(value))
    assert {part["role"]["value"] for part in parts} == {"StaticText"}
    return "".join(part["name"]["value"] for part in parts)


def right_of(page, value):
    """Photograph the strip just right of a value, where its focus ring is drawn."""
    edge = value.bounding_box()
    return page.screenshot(
        clip={
            "x": edge["x"] + edge["width"] + 1,
            "y": edge["y"] + edge["height"] / 2 - 2,
            "width": 4,
            "height": 4,
        }
    )


@pytest.mark.parametrize(
    ("value", "described"),
    [
        ("#run-history-pb-time", [EXACT_TIME]),
        (
            "#run-history-pb-body .cell-tooltip-affordance",
            ["Up ", " on your previous best of "],
        ),
        ("#run-history-card-time", [EXACT_TIME]),
        (
            "#run-history-typical-lead .cell-tooltip-affordance",
            ["The median of your last 20 runs.", "Middle 50%:"],
        ),
    ],
    ids=["pb age", "pb score", "latest run age", "typical score"],
)
def test_keyboard_focus_on_a_cards_value_opens_and_reads_its_hover(
    hover_page, value, described
):
    target = hover_page.locator(value)
    playwright.expect(target).to_have_count(1)
    expect_focus_reads_the_hover(hover_page, target, described)


def test_keyboard_focus_on_the_typical_phrase_opens_and_reads_its_hover(hover_page):
    """In the run viewer, which draws the phrase as the latest-run card does.

    The sample's latest run is a new PB, whose card has no phrase.
    """
    page = hover_page
    row = next(row for row in run_rows(page) if row["displayed"] and not row["new_pb"])
    page.locator(f"{GRID} [row-id='{row['id']}'] [col-id='time']").click()
    phrase = page.locator(".run-viewer-comparison .cell-tooltip-affordance")
    playwright.expect(phrase).to_have_count(1)
    assert shown_first(phrase).endswith("typical at session start")
    expect_focus_reads_the_hover(
        page, phrase, ["Typical score when this run's session began: "]
    )


def set_props(page, component, props):
    page.evaluate(
        "([id, props]) => window.dash_clientside.set_props(id, props)",
        [component, props],
    )


def test_keyboard_focus_on_a_notes_age_opens_and_reads_its_hover(hover_page):
    """The sample has no note, so the page is given one to show."""
    page = hover_page
    set_props(
        page,
        "run-history-note-card",
        {"className": "run-history-note-card run-history-note-card-note"},
    )
    set_props(page, "run-history-note-edited-at", {"data": 1_760_000_000})
    age = page.locator("#run-history-note-time")
    playwright.expect(age).to_be_visible()
    assert shown_first(age).endswith(" ago")
    expect_focus_reads_the_hover(page, age, [EXACT_TIME])


def test_the_position_is_a_tab_stop_only_while_it_has_a_hover(hover_page):
    """The script that words the hover adds the tab stop and takes it away.

    The sample has no KovaaK's username, so the page is given a position. The
    polling interval would write the empty one back within a second.
    """
    page = hover_page
    set_props(page, "run-history-polling-interval", {"disabled": True})
    page.wait_for_load_state("networkidle")
    target = page.locator("#run-history-position-target")
    words = page.locator("#run-history-position-words")
    refresh = page.locator("#run-history-position-refresh-button")
    playwright.expect(target).to_have_attribute("tabindex", "-1")
    playwright.expect(words).to_be_empty()
    refresh.focus()
    page.keyboard.press("Shift+Tab")
    playwright.expect(target).not_to_be_focused()

    set_props(page, "run-history-position", {"children": "90.50% percentile"})
    set_props(page, "run-history-position-of-total", {"data": "Position 10 of 105"})
    set_props(page, "run-history-position-updated-ts", {"data": 1_760_000_000})
    playwright.expect(target).to_have_attribute("tabindex", "0")
    expect_focus_reads_the_hover(
        page, target, ["Position 10 of 105", "Last updated ", EXACT_TIME]
    )
    page.keyboard.press("Tab")
    playwright.expect(refresh).to_be_focused()
    page.keyboard.press("Shift+Tab")

    # A poll writes the value again, which must leave the words and the focus.
    set_props(page, "run-history-position", {"children": "91.00% percentile"})
    set_props(page, "run-history-position-of-total", {"data": "Position 9 of 105"})
    playwright.expect(words).to_contain_text("Position 9 of 105")
    playwright.expect(target).to_be_focused()
    assert handed_to_a_screen_reader(page).startswith(
        "91.00% percentile. Position 9 of 105. Last updated "
    )

    set_props(page, "run-history-position-of-total", {"data": None})
    set_props(page, "run-history-position-updated-ts", {"data": None})
    playwright.expect(target).to_have_attribute("tabindex", "-1")
    playwright.expect(words).to_be_empty()
