"""Build the Leaderboards page and its callbacks.

The page shows the accuracy and the sensitivity a scenario's top 100 players
set their scores with, as two histograms and a table. It needs no KovaaK's
username, and no run of the player's own.

One promise shapes the callbacks: the page contacts KovaaK's only when the
player picks a scenario or presses Refresh, and never because it was opened.
So the browser tells the server what the player did, as one ``Action`` at a
time, and not merely which scenario the dropdown holds:

1. ``_ACT_SCRIPT`` turns a change on the page into an action. Its call as the
   page opens is an ``open``, whatever scenario it finds.
2. ``answer_action`` answers the action, and alone decides whether to fetch.
3. ``_SHOW_SCRIPT`` draws the answer, if no later action has been taken.
"""

import logging
from typing import Any, Literal, TypedDict

import dash
import dash_ag_grid as dag
import dash_mantine_components as dmc
from dash import Input, Output, State, callback, clientside_callback, dcc, html

from source.components.chart_options import (
    SETTINGS_HELP_TOOLTIP_WIDTH,
    TOOLTIP_EVENTS,
)
from source.components.control_name import control_name
from source.components.local_icon import local_icon
from source.components.scenario_selection import SELECT_HIGHLIGHT_ON_OPEN_CLASS
from source.kovaaks.api_service import (
    get_scenarios_with_leaderboards,
    record_interactive_activity,
)
from source.kovaaks.leaderboards_service import (
    Leaderboard,
    LeaderboardEntry,
    fetch_leaderboard,
    is_fresh,
    stored_leaderboard,
)
from source.pages.page_title import page_title
from source.plot.leaderboard_charts import (
    ACCURACY,
    SENSITIVITY,
    Figure,
    describe,
    format_one_decimal,
    leaderboard_histogram,
)
from source.plot.plot_service import generate_placeholder_plot
from source.utilities.notifications import (
    NOTIFICATION_CONTAINER_ID,
    TOAST_CHANNEL_REGISTRY_STORE_ID,
    ChannelEmission,
    channel_toasts,
    toast,
)
from source.utilities.utilities import format_percent, format_score

logger = logging.getLogger(__name__)

PAGE_ID = "leaderboards-page"
SCENARIO_ID = "leaderboards-scenario"
# The browser stores the last scenario under this id, so changing it forgets
# every player's.
LAST_SCENARIO_STORE_ID = "leaderboards-last-scenario"
ACTION_STORE_ID = "leaderboards-action"
ANSWER_STORE_ID = "leaderboards-answer"
AGE_INTERVAL_ID = "leaderboards-age-interval"
LINE_ID = "leaderboards-line"
REFRESH_ID = "leaderboards-refresh"
REFRESH_DESCRIPTION_ID = "leaderboards-refresh-description"
MESSAGE_ID = "leaderboards-message"
ACCURACY_GRAPH_ID = "leaderboards-accuracy-graph"
ACCURACY_CHART_ID = "leaderboards-accuracy-chart"
SENSITIVITY_GRAPH_ID = "leaderboards-sensitivity-graph"
SENSITIVITY_CHART_ID = "leaderboards-sensitivity-chart"
TABLE_ID = "leaderboards-table"

# The page's class says which of its parts the stylesheet shows.
OPENING_CLASS = "leaderboards-page leaderboards-opening"
LOADING_CLASS = "leaderboards-page leaderboards-loading"
MESSAGE_CLASS = "leaderboards-page leaderboards-shows-message"
CHARTS_CLASS = "leaderboards-page leaderboards-shows-charts"

NOTHING_FOUND_TEXT = (
    "No scenario found. The list holds the scenarios whose leaderboard the app knows."
)
REFRESH_LABEL = "Refresh"
REFRESH_TOOLTIP = "Fetch this leaderboard live from KovaaK's."
LOADING_TEXT = "Loading…"
NO_SCENARIO_TEXT = "Select a scenario to load its leaderboard from KovaaK's."
NO_SCORES_TEXT = "This leaderboard has no scores yet."
UNKNOWN_TEXT = "N/A"

# One channel, as for a position refresh: the two verdicts on one click
# exclude each other.
_REFRESH_PROBLEM_CHANNEL = "leaderboards-refresh-problem"

_COLOR_SCHEMES = ("light", "dark")

dash.register_page(
    __name__,
    path="/leaderboards",
    name="Leaderboards",
    title=page_title("Leaderboards"),
)


class Action(TypedDict):
    """What the player did, or that the page opened.

    ``number`` counts the page's actions, so an answer can be matched to the
    latest one. ``scenario`` is ``None`` with none picked.
    """

    scenario: str | None
    number: int
    kind: Literal["open", "pick", "clear", "refresh"]


def _message(
    scenario: str | None, leaderboard: Leaderboard | None, *, failed: bool
) -> list | None:
    """Say why there are no charts, or return ``None`` when there are some."""
    if scenario is None:
        return [NO_SCENARIO_TEXT]
    if leaderboard is None:
        if failed:
            return [
                "Couldn't load this leaderboard. Click ",
                control_name(REFRESH_LABEL),
                " to try again.",
            ]
        return [
            "This leaderboard isn't loaded yet. Click ",
            control_name(REFRESH_LABEL),
            " to load it.",
        ]
    return None if leaderboard.entries else [NO_SCORES_TEXT]


def players_text(leaderboard: Leaderboard) -> str:
    """Say how many players the page counts, and of how many."""
    count, total = len(leaderboard.entries), leaderboard.total_players
    if count < total:
        return f"Top {count} of {total:,} players"
    if total > 1:
        return f"All {total} players"
    return "1 player" if total else "0 players"


def _chart(figure: Figure, known: list[float], player_count: int) -> dict[str, Any]:
    """Draw one figure in both color schemes, with its description.

    Both, because the browser picks one as it draws: a scheme changed while an
    answer is on its way then needs no second request.
    """
    return {
        "description": describe(figure, known, player_count),
        **{
            scheme: leaderboard_histogram(figure, known, player_count, scheme)
            for scheme in _COLOR_SCHEMES
        },
    }


def _row(entry: LeaderboardEntry) -> dict[str, Any]:
    accuracy, cm360 = entry.accuracy, entry.known_cm360
    return {
        "position": entry.position,
        "position_display": f"{entry.position:,}",
        "score": entry.score,
        "score_display": format_score(entry.score),
        "accuracy": accuracy,
        "accuracy_display": UNKNOWN_TEXT
        if accuracy is None
        else format_percent(accuracy / 100),
        "cm360": cm360,
        "cm360_display": UNKNOWN_TEXT if cm360 is None else format_one_decimal(cm360),
    }


def _charts(entries: list[LeaderboardEntry]) -> dict[str, Any]:
    """Build both charts and the table's rows from one list of entries."""
    accuracies = [entry.accuracy for entry in entries]
    sensitivities = [entry.known_cm360 for entry in entries]
    return {
        "accuracy": _chart(
            ACCURACY, [value for value in accuracies if value is not None], len(entries)
        ),
        "sensitivity": _chart(
            SENSITIVITY,
            [value for value in sensitivities if value is not None],
            len(entries),
        ),
        "rows": [_row(entry) for entry in entries],
    }


def build_answer(
    action: Action, leaderboard: Leaderboard | None, *, failed: bool
) -> dict[str, Any]:
    """Build everything the page shows in answer to an action.

    ``leaderboard`` is what there is to draw, and ``failed`` whether a fetch
    for this action failed. ``players`` and ``fetched_at`` make the line beside
    the dropdown, and are ``None`` with no leaderboard. ``charts`` is ``None``
    when ``message`` stands in their place.
    """
    message = _message(action["scenario"], leaderboard, failed=failed)
    return {
        "number": action["number"],
        "message": message,
        "players": None if leaderboard is None else players_text(leaderboard),
        "fetched_at": None
        if leaderboard is None
        else leaderboard.fetched_at.timestamp(),
        "from_cache": failed,
        "charts": None
        if leaderboard is None or message
        else _charts(leaderboard.entries),
    }


def _leaderboard_for(scenario: str, kind: str) -> tuple[Leaderboard | None, bool]:
    """Find what an action draws, and whether a fetch for it failed.

    An ``open`` never fetches, however old the stored copy is. A ``pick``
    fetches unless the copy is fresh, and a ``refresh`` always does. Either
    counts as the player's activity, which the percentile worker waits for.
    """
    if kind == "open":
        return stored_leaderboard(scenario), False
    record_interactive_activity()
    if kind == "pick":
        stored = stored_leaderboard(scenario)
        if stored is not None and is_fresh(stored):
            return stored, False
    fetched = fetch_leaderboard(scenario)
    if fetched is not None:
        return fetched, False
    return stored_leaderboard(scenario), True


def _refresh_failed_toast(*, has_copy: bool) -> dict[str, Any]:
    """Answer a Refresh click that failed, by whether a copy is on screen."""
    if has_copy:
        return toast(
            _REFRESH_PROBLEM_CHANNEL,
            "Refresh failed · data from cache",
            "Couldn't refresh. The leaderboard shown is from cache.",
            color="yellow",
            icon=local_icon("material-symbols:refresh-rounded"),
        )
    return toast(
        _REFRESH_PROBLEM_CHANNEL,
        "Leaderboard refresh failed",
        "Couldn't load this leaderboard.",
        color="red",
        icon=local_icon("material-symbols:refresh-rounded"),
    )


@callback(
    Output(ANSWER_STORE_ID, "data"),
    Output(NOTIFICATION_CONTAINER_ID, "sendNotifications", allow_duplicate=True),
    Output(NOTIFICATION_CONTAINER_ID, "hideNotifications", allow_duplicate=True),
    Output(TOAST_CHANNEL_REGISTRY_STORE_ID, "data", allow_duplicate=True),
    # The only input. Dash drops the answer to an earlier call of a callback
    # that has been called again, its toast included, so an action's answer is
    # dropped once the player has taken another. A second input would drop it,
    # and fetch again, for something the player didn't ask for.
    Input(ACTION_STORE_ID, "data"),
    State(TOAST_CHANNEL_REGISTRY_STORE_ID, "data"),
    prevent_initial_call=True,
)
def answer_action(
    action: Action | None, toast_channels: dict[str, str | None]
) -> tuple[Any, ...]:
    """Answer the player's latest action: fetch if it asked to, then draw.

    A failed Refresh click also gets a toast. The next Refresh that works, or a
    pick, takes that toast down.
    """
    nothing: tuple[Any, ...] = (dash.no_update,) * len(ChannelEmission._fields)
    if not action:
        # An ``allow_duplicate`` callback can be called once as the page
        # mounts, whatever ``prevent_initial_call`` says.
        return dash.no_update, *nothing
    scenario, kind = action["scenario"], action["kind"]
    if scenario is None:
        return build_answer(action, None, failed=False), *nothing
    leaderboard: Leaderboard | None = None
    failed = True
    try:
        leaderboard, failed = _leaderboard_for(scenario, kind)
        answer = build_answer(action, leaderboard, failed=failed)
    except Exception:
        # Without an answer the page would say Loading… until the next action.
        logger.exception('Failed to show the leaderboard of "%s"', scenario)
        leaderboard, failed = None, True
        answer = build_answer(action, None, failed=True)
    if kind == "refresh" and failed:
        problem = _refresh_failed_toast(has_copy=leaderboard is not None)
        return answer, *channel_toasts([problem], toast_channels)
    if kind == "open":
        return answer, *nothing
    return answer, *channel_toasts(
        [], toast_channels, clears=(_REFRESH_PROBLEM_CHANNEL,)
    )


# Turn a change on the page into an action, and show at once what the action
# itself changes.
#
# With no action yet, the page has just opened. The script then puts the last
# scenario in the dropdown itself, and the action it writes is its note of
# having done so: a value that differs from the note is the player's own pick.
# Dash's ``persistence`` would put the scenario there instead, and report it
# as it reports a pick. The note is in memory only, and ``layout`` sees to it
# that it goes when the page does.
#
# The last scenario is stored as the pick is made, not as its answer arrives,
# so a reload while it loads opens on the scenario the player picked.
_ACT_SCRIPT = f"""
(value, _clicks, action, last, scenarios) => {{
    const same = window.dash_clientside.no_update;
    if (!action) {{
        const scenario = scenarios.includes(last) ? last : null;
        return [
            scenario,
            {{scenario, number: 1, kind: "open"}},
            last && !scenario ? null : same,
            same,
            !scenario,
            same,
        ];
    }}
    const scenario = value || null;
    const number = action.number + 1;
    if (scenario !== action.scenario) {{
        return [
            same,
            {{scenario, number, kind: scenario ? "pick" : "clear"}},
            scenario,
            scenario ? "{LOADING_CLASS}" : same,
            !scenario,
            false,
        ];
    }}
    const pressed = window.dash_clientside.callback_context.triggered.some(
        (trigger) => trigger.prop_id === "{REFRESH_ID}.n_clicks" && trigger.value
    );
    if (pressed && scenario) {{
        return [same, {{scenario, number, kind: "refresh"}}, same, same, same, true];
    }}
    return Array(6).fill(same);
}}
"""

clientside_callback(
    _ACT_SCRIPT,
    Output(SCENARIO_ID, "value"),
    Output(ACTION_STORE_ID, "data"),
    Output(LAST_SCENARIO_STORE_ID, "data"),
    Output(PAGE_ID, "className"),
    Output(REFRESH_ID, "disabled"),
    Output(REFRESH_ID, "loading"),
    Input(SCENARIO_ID, "value"),
    Input(REFRESH_ID, "n_clicks"),
    State(ACTION_STORE_ID, "data"),
    # State, not Input: another tab's pick writes this store in every tab.
    State(LAST_SCENARIO_STORE_ID, "data"),
    State(SCENARIO_ID, "data"),
)

# Draw an answer. The player can act between the answer's arrival and this
# call, and the answer is then no longer the latest action's.
#
# A chart is given a copy of its figure, here and as it is recolored. Plotly
# writes a click on a legend entry into the figure it holds, but not all of it:
# drawn again, the answer's own would have the entry faded and its band there.
_SHOW_SCRIPT = f"""
(answer, scheme, action) => {{
    const same = window.dash_clientside.no_update;
    if (!answer || answer.number !== action.number) {{
        return Array(8).fill(same);
    }}
    const charts = answer.charts;
    if (!charts) {{
        return [
            "{MESSAGE_CLASS}", false, answer.message, same, same, same, same, [],
        ];
    }}
    const colors = scheme === "dark" ? "dark" : "light";
    return [
        "{CHARTS_CLASS}",
        false,
        null,
        structuredClone(charts.accuracy[colors]),
        charts.accuracy.description,
        structuredClone(charts.sensitivity[colors]),
        charts.sensitivity.description,
        charts.rows,
    ];
}}
"""

clientside_callback(
    _SHOW_SCRIPT,
    Output(PAGE_ID, "className", allow_duplicate=True),
    Output(REFRESH_ID, "loading", allow_duplicate=True),
    Output(MESSAGE_ID, "children"),
    Output(ACCURACY_GRAPH_ID, "figure"),
    Output(ACCURACY_CHART_ID, "aria-label"),
    Output(SENSITIVITY_GRAPH_ID, "figure"),
    Output(SENSITIVITY_CHART_ID, "aria-label"),
    Output(TABLE_ID, "rowData"),
    Input(ANSWER_STORE_ID, "data"),
    State("color-scheme-switch", "computedColorScheme"),
    State(ACTION_STORE_ID, "data"),
    prevent_initial_call=True,
)

# Recolor what is on screen. A callback of its own, because Dash holds one
# back while any of its inputs is on its way: as an input of the script that
# draws, the scheme would wait for a slow Refresh.
clientside_callback(
    """
    (scheme, answer) => {
        const charts = answer && answer.charts;
        if (!charts) {
            return Array(2).fill(window.dash_clientside.no_update);
        }
        const colors = scheme === "dark" ? "dark" : "light";
        return [
            structuredClone(charts.accuracy[colors]),
            structuredClone(charts.sensitivity[colors]),
        ];
    }
    """,
    Output(ACCURACY_GRAPH_ID, "figure", allow_duplicate=True),
    Output(SENSITIVITY_GRAPH_ID, "figure", allow_duplicate=True),
    Input("color-scheme-switch", "computedColorScheme"),
    State(ANSWER_STORE_ID, "data"),
    prevent_initial_call=True,
)

# The line is worded in the browser, on every answer and every 30 seconds, so
# its age stays true of a page left open.
clientside_callback(
    """
    (answer) => {
        if (!answer || !answer.players) {
            return "";
        }
        const age = window.dashAgGridFunctions.relativeTime(answer.fetched_at, "");
        const cached = answer.from_cache ? " · from cache" : "";
        return `${answer.players} · Last updated ${age}${cached}`;
    }
    """,
    Output(LINE_ID, "children"),
    Input(ANSWER_STORE_ID, "data"),
    Input(AGE_INTERVAL_ID, "n_intervals"),
)


def _refresh_button() -> html.Div:
    """Build Refresh, with its hover's words for a screen reader too.

    dmc's tooltip puts its description on a box around the button and only
    while the button has focus, and NVDA doesn't read it there. So the button
    has a description of its own, from words that are in the page all along.
    """
    return html.Div(
        [
            dmc.Tooltip(
                dmc.Button(
                    REFRESH_LABEL,
                    id=REFRESH_ID,
                    variant="subtle",
                    size="compact-xs",
                    disabled=True,
                    leftSection=local_icon(
                        "material-symbols:refresh-rounded", width=14
                    ),
                    **{"aria-describedby": REFRESH_DESCRIPTION_ID},
                ),
                boxWrapperProps={"className": "leaderboards-refresh-target"},
                label=REFRESH_TOOLTIP,
                events=TOOLTIP_EVENTS,
                multiline=True,
                withArrow=True,
                w=SETTINGS_HELP_TOOLTIP_WIDTH,
            ),
            html.Span(REFRESH_TOOLTIP, hidden=True, id=REFRESH_DESCRIPTION_ID),
        ],
        className="leaderboards-refresh",
    )


def _top_row() -> html.Div:
    """Build the scenario dropdown, the leaderboard's line, and Refresh."""
    return html.Div(
        [
            dmc.Select(
                allowDeselect=False,
                # Without ``autoSelectOnBlur``, which Run History's dropdown
                # has: it picks the highlighted scenario when the player
                # clicks away or presses Tab, and a pick here can fetch.
                checkIconPosition="right",
                classNames={"input": SELECT_HIGHLIGHT_ON_OPEN_CLASS},
                className="leaderboards-scenario",
                clearable=True,
                data=get_scenarios_with_leaderboards(),
                id=SCENARIO_ID,
                label="Scenario",
                maxDropdownHeight="75vh",
                nothingFoundMessage=NOTHING_FOUND_TEXT,
                placeholder="Scenario name",
                scrollAreaProps={"type": "auto"},
                searchable=True,
                # No ``persistence``: see ``_ACT_SCRIPT``.
                value=None,
            ),
            html.Div(
                [
                    html.Span(id=LINE_ID, className="leaderboards-line"),
                    _refresh_button(),
                ],
                className="leaderboards-meta",
            ),
        ],
        className="leaderboards-top-row",
    )


def _chart_box(chart_id: str, graph_id: str) -> html.Div:
    """Build a chart as one image, which its description names."""
    return html.Div(
        dcc.Graph(
            id=graph_id,
            figure=generate_placeholder_plot(),
            className="leaderboards-graph",
            # plotly holds a legend click for this long, in case a second one
            # makes it a double-click. By then a Refresh or a change of color
            # scheme may have drawn a new chart, and the click would hide a band
            # on that one.
            config={"displayModeBar": False, "doubleClickDelay": 0},
            responsive=True,
        ),
        id=chart_id,
        className="leaderboards-chart",
        role="img",
    )


def _column(field: str, header: str) -> dict[str, Any]:
    return {
        "field": field,
        "headerName": header,
        "valueFormatter": {"function": f"params.data.{field}_display"},
    }


def _table() -> dag.AgGrid:
    """Build the table of the top players, which names none of them."""
    return dag.AgGrid(
        id=TABLE_ID,
        className="ag-theme-quartz leaderboards-table",
        columnDefs=[
            {**_column("position", "Position"), "sort": "asc"},
            _column("score", "Score"),
            _column("accuracy", "Accuracy"),
            _column("cm360", "cm/360"),
        ],
        rowData=[],
        defaultColDef={
            # An unknown value goes last in both directions.
            "comparator": {"function": "nullsLastComparator"},
            "flex": 1,
            "resizable": False,
            "sortable": True,
            "suppressMovable": True,
            "type": "rightAligned",
            "unSortIcon": True,
        },
        dashGridOptions={
            "animateRows": False,
            # Rows in reading order, and every cell drawn, so that the
            # browser's own search finds them all. Otherwise the grid leaves
            # out what is scrolled out of view.
            "ensureDomOrder": True,
            "suppressColumnVirtualisation": True,
            # The table shows only with rows in it, and the overlay would
            # flash as the first ones arrive.
            "suppressNoRowsOverlay": True,
            "suppressRowVirtualisation": True,
        },
        # In place of dash-ag-grid's own 400px, which it keeps unless a style
        # names another height.
        style={"height": "100%", "width": "100%"},
    )


def layout(**_kwargs: str | list[str]) -> html.Div:
    """Build the page, with nothing in it until its first action is answered.

    Mounted anew every time. When the player comes back before the page they
    left for has drawn, Dash would otherwise put this layout into the components
    still on screen. The action's store would keep its value and the dropdown
    report the ``None`` it was given, which reads as the player clearing it.
    """
    page = html.Div(
        [
            dcc.Store(id=LAST_SCENARIO_STORE_ID, storage_type="local"),
            dcc.Store(id=ACTION_STORE_ID),
            dcc.Store(id=ANSWER_STORE_ID),
            dcc.Interval(id=AGE_INTERVAL_ID, interval=30_000, n_intervals=0),
            _top_row(),
            html.Div(LOADING_TEXT, className="leaderboards-loading-text"),
            html.Div(id=MESSAGE_ID, className="leaderboards-message"),
            html.Div(
                [
                    _chart_box(ACCURACY_CHART_ID, ACCURACY_GRAPH_ID),
                    _chart_box(SENSITIVITY_CHART_ID, SENSITIVITY_GRAPH_ID),
                    html.Div(_table(), className="leaderboards-table-box"),
                ],
                className="leaderboards-columns",
            ),
        ],
        id=PAGE_ID,
        className=OPENING_CLASS,
    )
    return dash.remount(page)
