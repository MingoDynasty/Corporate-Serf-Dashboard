"""Build the Chart options panel and wire its callbacks to a page's ids.

A page that hosts the panel fills in a ``ChartOptionsIds``, builds
``chart_options_toggle`` and ``chart_options_panel`` from it in its layout,
and calls ``register_chart_options`` with it once, at import. The callbacks
are plain functions here and are registered once per page.
"""

import json
from typing import NamedTuple

import dash_mantine_components as dmc
import plotly.graph_objects as go
from dash import (
    Input,
    NoUpdate,
    Output,
    Patch,
    State,
    callback,
    clientside_callback,
    ctx,
    no_update,
)

from source.components.control_name import control_name
from source.components.local_icon import local_icon
from source.components.score_threshold import (
    SCORE_THRESHOLD_PERCENTAGE_MAX,
    SCORE_THRESHOLD_PERCENTAGE_MIN,
)
from source.plot.plot_service import (
    LATEST_RUN_TRACE_NAME,
    POINT_SIZE_DEFAULT,
    POINT_SIZE_OPTIONS,
    apply_light_dark_mode,
    apply_point_appearance,
    apply_runs_below_view_color,
    apply_typical_score_colors,
    generate_placeholder_plot,
    generated_point_color,
    latest_run_ring_opacity,
    show_latest_run_ring,
)

TOOLTIP_EVENTS = {"hover": True, "focus": True, "touch": True}
SETTINGS_HELP_TOOLTIP_WIDTH = 280
SETTINGS_HELP_TARGET_CLASS = "settings-help-target"
SETTINGS_HELP_TEXT: dict[str, str | list] = {
    "automatically-change-scenario": [
        "Automatically selects the scenario you just played when a new run is "
        "detected. If the ",
        control_name("Playlist filter"),
        " doesn't list that scenario, the filter is cleared. It waits while a "
        "scenario note has unsaved changes.",
    ],
    "rank-overlay": (
        "Shows the selected playlist's rank threshold lines on the graph when "
        "rank data is available."
    ),
    "show-all-ranks": [
        "Draws every rank in the playlist's ladder instead of only the ones "
        "around your plotted scores. Needs ",
        control_name("Rank thresholds"),
        " turned on.",
    ],
    "accuracy-targets": [
        "Shows beside each rank line an estimate of the accuracy that rank "
        "needs when you hold the fire button for the whole run. It's "
        "calculated from your runs, on scenarios where your score follows your "
        "accuracy, such as tracking. Needs ",
        control_name("Rank thresholds"),
        " turned on.",
    ],
    "high-score-overlay": (
        "Shows your current personal best score as a reference line on the graph."
    ),
    "typical-score-overlay": [
        "Draws your typical score: the median of your last 20 runs, or of all "
        "your runs if you have fewer. It's faded where too few of them are "
        "recent. ",
        control_name("Score vs Sensitivity"),
        " doesn't show the line or bands.",
    ],
    "middle-50-overlay": [
        "Shades the middle 50% of the runs behind your typical score. A "
        "narrower band means more consistent scores. ",
        control_name("Score vs Sensitivity"),
        " doesn't show this band.",
    ],
    "middle-80-overlay": [
        "Shades the middle 80% of the runs behind your typical score, in a "
        "lighter shade than the middle 50%. ",
        control_name("Score vs Sensitivity"),
        " doesn't show this band.",
    ],
    # The numbers are ``source/plot/score_axis_fit.py``'s own.
    "fit-to-most-runs": [
        "Leaves your lowest run out of view when that narrows the range of "
        "scores shown by at least 15%. With more than 100 runs on the chart, up "
        "to the lowest 1% can go, rounded up. Your newest 20, the typical score "
        "and its bands always stay in view. ",
        control_name("Score vs Sensitivity"),
        " isn't fitted.",
    ],
    "score-threshold-overlay": (
        "Shows a score goal line based on the selected percentage of your "
        "current personal best."
    ),
    "score-threshold-percentage": (
        "Sets the score goal as a percentage of your personal best. On a "
        "scenario scored by completion time, it's a percentage of your "
        "personal best's pace instead, when the app can measure pace "
        "reliably. Otherwise, it stays a percentage of your score. The "
        "overlay line tracks your current personal best. A run is judged "
        "against the personal best you had before the run."
    ),
}
# The chart options inspector. Its collapsed class is the open state: hiding
# with ``display: none`` takes the controls out of the tab order and the
# accessibility tree while leaving them mounted, so their persisted values keep
# feeding the graph callbacks either way.
CHART_OPTIONS_PANEL_CLASS = "chart-options-panel"
CHART_OPTIONS_PANEL_HIDDEN_CLASS = "chart-options-panel-hidden"
# The Run Data Points group. Both controls persist in the browser like their
# siblings, so their layout defaults -- Default and an empty color -- must not
# move: changing a persisted control's layout default silently discards every
# value the browser already stored under its id.
CHART_OPTIONS_FIELD_CLASS = "chart-options-field"
POINT_COLOR_DEFAULT = ""
# The empty field previews the generated point color. Mantine paints the
# preview of an empty ColorInput white, so the stylesheet repaints it from
# these custom properties while the placeholder shows, one per color scheme
# because the graph's templates differ; the values come from plot_service so
# the swatch and the graph cannot disagree.
POINT_COLOR_FIELD_CLASS = "point-color-field"
POINT_COLOR_DEFAULT_CSS_VARIABLES = {
    "light": "--point-color-default-light",
    "dark": "--point-color-default-dark",
}
# Eight color families, one shade each, chosen per family against both real
# plot backgrounds (#ffffff light, #242424 dark) rather than by taking one
# Mantine shade index across the board. Yellow, lime, gray, and dark are
# omitted; the 2026-08-20 entry in docs/decision_log/ carries the reasoning
# and the contrast table.
POINT_COLOR_SWATCHES = [
    "#1c7ed6",  # blue-7
    "#0c8599",  # cyan-8
    "#099268",  # teal-8
    "#2b8a3e",  # green-9
    "#d9480f",  # orange-9
    "#f03e3e",  # red-7
    "#be4bdb",  # grape-6
    "#e64980",  # pink-6
]


class ChartOptionsIds(NamedTuple):
    """The component ids one page gives its Chart options block.

    Two pages need two sets: the callbacks are registered once per set, and
    Dash allows one callback per output. The browser stores a remembered
    control's value under its id, so changing an id a page already uses
    resets that setting for every user.

    ``graph`` and ``cached_plot`` are the page's own. The block reads the
    unstyled figure from the store and writes the styled one to the graph,
    and builds neither.
    """

    panel: str
    toggle: str
    rank_overlay: str
    show_all_ranks: str
    accuracy_targets: str
    high_score_overlay: str
    typical_score_overlay: str
    middle_50_overlay: str
    middle_80_overlay: str
    fit_to_most_runs: str
    point_size: str
    point_size_label: str
    point_color: str
    point_color_default: str
    score_threshold_overlay: str
    score_threshold_percentage: str
    graph: str
    cached_plot: str


def settings_help_label(
    label: str, help_text: str | list, *, icon_size: str | int = "sm"
) -> dmc.Group:
    """Build a control's label with a help icon that shows the text on hover.

    ``icon_size`` is the icon button's Mantine size, or its side in px.
    """
    return dmc.Group(
        [
            # `inherit` so the label text takes the enclosing <label>'s font
            # instead of dmc.Text's own defaults (md/400). Without it these
            # labels render 16px/400 beside the 14px/700 of every label
            # passed as a plain string.
            dmc.Text(label, span=True, inherit=True),
            dmc.Tooltip(
                dmc.ActionIcon(
                    local_icon("material-symbols:info-outline", width=16),
                    className="settings-help-icon",
                    color="gray",
                    radius="xl",
                    size=icon_size,
                    variant="subtle",
                    **{"aria-label": f"{label} help"},
                ),
                # dmc wraps the icon in a box of its own, a block whose line
                # is taller than a small icon; the class lets a page lay it
                # out.
                boxWrapperProps={"className": SETTINGS_HELP_TARGET_CLASS},
                label=help_text,
                events=TOOLTIP_EVENTS,
                multiline=True,
                withArrow=True,
                w=SETTINGS_HELP_TOOLTIP_WIDTH,
            ),
        ],
        align="center",
        gap="xs",
        wrap="nowrap",
    )


def apply_graph_appearance(
    color_scheme: str,
    plot_json: str | None,
    point_size: str,
    point_color: str,
) -> go.Figure:
    """Apply the theme and the Run Data Points preferences to the graph.

    Everything here is presentation over the figure the page's chart callback
    already built and cached, which is what keeps a size or color change from
    rereading scenario data or rebuilding overlays.
    ``plot_json`` is that cached figure, and ``point_color`` is an explicit
    color or empty for Default.
    """
    if not plot_json:
        plot_json = generate_placeholder_plot().to_json()
    figure = apply_light_dark_mode(go.Figure(json.loads(plot_json)), color_scheme)
    apply_typical_score_colors(figure, color_scheme)
    apply_runs_below_view_color(figure, color_scheme)
    return apply_point_appearance(figure, point_size, point_color)


def latest_run_ring_patch(
    plot_json: str | None, latest_run_id: str | None
) -> Patch | NoUpdate:
    """Show or hide the ring on the graph as it stands, changing nothing else.

    Returns a patch of the one trace, or ``no_update`` for a figure with no
    ring. ``plot_json`` is the cached figure, read only for where the ring is
    and which run it is round.

    A patch preserves the player's zoom when only the highlighted run's
    identity changes. A stale cached figure must not ring another run while
    the selection's new figure is on its way.
    """
    if not plot_json:
        return no_update
    for index, trace in enumerate(json.loads(plot_json).get("data", [])):
        if trace.get("name") == LATEST_RUN_TRACE_NAME:
            patch = Patch()
            patch["data"][index]["opacity"] = latest_run_ring_opacity(
                trace.get("meta"), latest_run_id
            )
            return patch
    return no_update


def apply_graph_appearance_ringing_latest_run(  # noqa: PLR0913
    color_scheme: str,
    plot_json: str | None,
    point_size: str,
    point_color: str,
    latest_run_id: str | None,
    *,
    only_the_latest_run_changed: bool,
) -> go.Figure | Patch | NoUpdate:
    """Style the graph as ``apply_graph_appearance`` does, and ring the latest run.

    ``latest_run_id`` is the id of the selected scenario's latest run, as
    reported by the card. The cached figure rings its own scenario's newest
    run, and the ring shows while the two are the same run. A figure from a
    different selection cannot ring a run the card no longer reports.
    With ``only_the_latest_run_changed`` the answer is a patch of the ring
    alone, preserving the chart's zoom.
    """
    if only_the_latest_run_changed:
        return latest_run_ring_patch(plot_json, latest_run_id)
    figure = apply_graph_appearance(color_scheme, plot_json, point_size, point_color)
    return show_latest_run_ring(figure, latest_run_id, color_scheme)


def clear_point_color(n_clicks: int | None) -> str | NoUpdate:
    """
    Returns the point color to Default.
    :param n_clicks: clicks on the Use default action.
    :return: the empty value that means Default.
    """
    if not n_clicks:
        return no_update
    return POINT_COLOR_DEFAULT


def _chart_options_panel_class(opened: bool) -> str:
    """Return the inspector's class list for the open or collapsed state."""
    if opened:
        return CHART_OPTIONS_PANEL_CLASS
    return f"{CHART_OPTIONS_PANEL_CLASS} {CHART_OPTIONS_PANEL_HIDDEN_CLASS}"


def toggle_chart_options(
    n_clicks: int | None, panel_class: str | None
) -> tuple[str | NoUpdate, str | NoUpdate]:
    """Open or collapse the chart options inspector.

    The panel's class is the open state and ``aria-expanded`` rides with it, so
    the ``n_clicks`` guard is unconditional: the inspector starts closed on
    every visit, and under DashProxy a callback can fire once on page load with
    nothing triggering it, which would spring the panel open on arrival.
    """
    if not n_clicks:
        return no_update, no_update

    will_open = CHART_OPTIONS_PANEL_HIDDEN_CLASS in (panel_class or "")
    return _chart_options_panel_class(will_open), "true" if will_open else "false"


def _chart_options_group(title: str, controls: list) -> dmc.Stack:
    """Group the inspector's controls under the concept they share."""
    return dmc.Stack(
        [dmc.Title(title, order=3, size="h6"), *controls],
        gap="xs",
    )


def chart_options_panel(ids: ChartOptionsIds) -> dmc.Paper:
    """Build the collapsible inspector that sits beside the chart."""
    # Its opaque background hides the wider plot while Plotly catches up
    # with the panel opening beside it.
    return dmc.Paper(
        withBorder=True,
        radius="sm",
        id=ids.panel,
        className=_chart_options_panel_class(False),
        children=[
            _chart_options_group(
                "Overlays",
                [
                    dmc.Switch(
                        id=ids.rank_overlay,
                        labelPosition="right",
                        label=settings_help_label(
                            "Rank thresholds",
                            SETTINGS_HELP_TEXT["rank-overlay"],
                        ),
                        checked=True,
                        persistence=True,
                    ),
                    dmc.Switch(
                        id=ids.show_all_ranks,
                        labelPosition="right",
                        label=settings_help_label(
                            "Show all ranks",
                            SETTINGS_HELP_TEXT["show-all-ranks"],
                        ),
                        checked=False,
                        persistence=True,
                    ),
                    # Off to start, and its default never changes: a later
                    # release that turned it on would turn it on in every
                    # browser, including those that had turned it off.
                    dmc.Switch(
                        id=ids.accuracy_targets,
                        labelPosition="right",
                        label=settings_help_label(
                            "Accuracy targets",
                            SETTINGS_HELP_TEXT["accuracy-targets"],
                        ),
                        checked=False,
                        persistence=True,
                    ),
                    dmc.Switch(
                        id=ids.high_score_overlay,
                        labelPosition="right",
                        label=settings_help_label(
                            "PB score",
                            SETTINGS_HELP_TEXT["high-score-overlay"],
                        ),
                        checked=True,
                        persistence=True,
                    ),
                    # The typical score's three, each on to start. Like every
                    # remembered control's, their defaults never change: the
                    # browser discards a stored choice once a later visit
                    # draws another default.
                    dmc.Switch(
                        id=ids.typical_score_overlay,
                        labelPosition="right",
                        label=settings_help_label(
                            "Typical score",
                            SETTINGS_HELP_TEXT["typical-score-overlay"],
                        ),
                        checked=True,
                        persistence=True,
                    ),
                    dmc.Switch(
                        id=ids.middle_50_overlay,
                        labelPosition="right",
                        label=settings_help_label(
                            "Middle 50%",
                            SETTINGS_HELP_TEXT["middle-50-overlay"],
                        ),
                        checked=True,
                        persistence=True,
                    ),
                    dmc.Switch(
                        id=ids.middle_80_overlay,
                        labelPosition="right",
                        label=settings_help_label(
                            "Middle 80%",
                            SETTINGS_HELP_TEXT["middle-80-overlay"],
                        ),
                        checked=True,
                        persistence=True,
                    ),
                ],
            ),
            # A group of its own: the switch draws nothing over the chart.
            _chart_options_group(
                "Score Axis",
                [
                    # Off to start, and its default never changes, for the
                    # reason the Accuracy targets switch gives.
                    dmc.Switch(
                        id=ids.fit_to_most_runs,
                        labelPosition="right",
                        label=settings_help_label(
                            "Fit to most runs",
                            SETTINGS_HELP_TEXT["fit-to-most-runs"],
                        ),
                        checked=False,
                        persistence=True,
                    ),
                ],
            ),
            _chart_options_group(
                "Run Data Points",
                [
                    # ``SegmentedControl`` doesn't read ``InputWrapper``'s label
                    # context, so its accessible name still needs the label id.
                    dmc.InputWrapper(
                        className=CHART_OPTIONS_FIELD_CLASS,
                        label="Point size",
                        labelElement="div",
                        labelProps={"id": ids.point_size_label},
                        size="sm",
                        children=dmc.SegmentedControl(
                            id=ids.point_size,
                            data=list(POINT_SIZE_OPTIONS),
                            value=POINT_SIZE_DEFAULT,
                            fullWidth=True,
                            persistence=True,
                            radius="sm",
                            size="sm",
                            **{"aria-labelledby": ids.point_size_label},
                        ),
                    ),
                    dmc.Box(
                        className=f"{CHART_OPTIONS_FIELD_CLASS} {POINT_COLOR_FIELD_CLASS}",
                        style={
                            variable: generated_point_color(scheme)
                            for scheme, variable in POINT_COLOR_DEFAULT_CSS_VARIABLES.items()
                        },
                        children=[
                            dmc.ColorInput(
                                id=ids.point_color,
                                label="Point color",
                                value=POINT_COLOR_DEFAULT,
                                # An empty field is Default, and says so.
                                placeholder="Default",
                                format="hex",
                                swatches=POINT_COLOR_SWATCHES,
                                # The component defaults to seven per row,
                                # which would wrap the eighth onto a row of
                                # its own.
                                swatchesPerRow=len(POINT_COLOR_SWATCHES),
                                withEyeDropper=False,
                                # Picking a swatch is a finished choice, and
                                # the dropdown covers Use default while it
                                # is open.
                                closeOnColorSwatchClick=True,
                                persistence=True,
                                radius="sm",
                                size="sm",
                                w="100%",
                            ),
                            # The only way back to Default: the field has no
                            # clear affordance of its own, and re-typing an
                            # empty hex value is not one.
                            dmc.Group(
                                dmc.Button(
                                    "Use default",
                                    id=ids.point_color_default,
                                    variant="subtle",
                                    size="compact-xs",
                                ),
                                gap="xs",
                            ),
                        ],
                    ),
                ],
            ),
            _chart_options_group(
                "Score Threshold",
                [
                    dmc.Switch(
                        id=ids.score_threshold_overlay,
                        labelPosition="right",
                        label=settings_help_label(
                            "Score threshold overlay",
                            SETTINGS_HELP_TEXT["score-threshold-overlay"],
                        ),
                        checked=True,
                        persistence=True,
                    ),
                    dmc.NumberInput(
                        id=ids.score_threshold_percentage,
                        label=settings_help_label(
                            "Score threshold percentage",
                            SETTINGS_HELP_TEXT["score-threshold-percentage"],
                        ),
                        # Mantine holds only the text to this range, so
                        # ``register_chart_options`` holds the value. A strict
                        # clamp would refuse the digits instead, and never
                        # show the player what the limit is.
                        min=SCORE_THRESHOLD_PERCENTAGE_MIN,
                        max=SCORE_THRESHOLD_PERCENTAGE_MAX,
                        persistence=True,
                        placeholder="Percentage",
                        radius="sm",
                        size="sm",
                        variant="default",
                        value=95,
                        # Fills the rail. A Mantine label is only as wide as
                        # its input, so the modal's 12em box would wrap this
                        # label and strand its help icon on the line above.
                        w="100%",
                        # Sent on Enter or on losing focus, never per
                        # keystroke. Every mark in the run list is judged by
                        # this value, and typing 90 over 95 passes through 9,
                        # so every mark would flicker through it.
                        debounce=True,
                    ),
                ],
            ),
        ],
    )


def chart_options_toggle(ids: ChartOptionsIds) -> dmc.Button:
    """Build the disclosure button that opens and collapses the inspector."""
    return dmc.Button(
        "Chart options",
        id=ids.toggle,
        variant="default",
        rightSection=local_icon(
            "material-symbols:keyboard-arrow-down",
            className="chart-options-toggle-chevron",
            width=20,
        ),
        **{"aria-controls": ids.panel, "aria-expanded": "false"},
    )


def register_chart_options(ids: ChartOptionsIds, *, latest_run: str) -> None:
    """Register the block's callbacks for one page's ids.

    Call once per page, at import, with the ids its layout is built from. The
    theme comes from the shell's color scheme switch, which every page shares.

    ``latest_run`` is the id of a store holding the selected scenario's
    latest run id, or ``None`` with no such run. The page's figures ring
    their scenario's newest run, and the graph's one callback takes the store
    as an input, so the ring is
    shown or hidden when the latest run changes. It is one callback and not a
    second writer of the figure, because Dash holds a callback back for a
    queued writer of one of its inputs: when a run lands on the chart's own
    scenario, the graph is written once, after both the new figure and the
    new latest run are in.
    """
    latest_run_prop = f"{latest_run}.data"

    @callback(
        Output(ids.graph, "figure"),
        Input("color-scheme-switch", "computedColorScheme"),
        Input(ids.cached_plot, "data"),
        Input(ids.point_size, "value"),
        Input(ids.point_color, "value"),
        Input(latest_run, "data"),
    )
    def ring_latest_run_on_graph(
        color_scheme: str,
        plot_json: str | None,
        point_size: str,
        point_color: str,
        latest_run_id: str | None,
    ) -> go.Figure | Patch | NoUpdate:
        """Style the graph, or only move the ring when nothing else changed."""
        return apply_graph_appearance_ringing_latest_run(
            color_scheme,
            plot_json,
            point_size,
            point_color,
            latest_run_id,
            only_the_latest_run_changed=(
                [trigger["prop_id"] for trigger in ctx.triggered] == [latest_run_prop]
            ),
        )

    callback(
        Output(ids.point_color, "value"),
        Input(ids.point_color_default, "n_clicks"),
        prevent_initial_call=True,
    )(clear_point_color)
    callback(
        Output(ids.panel, "className"),
        Output(ids.toggle, "aria-expanded"),
        Input(ids.toggle, "n_clicks"),
        State(ids.panel, "className"),
        prevent_initial_call=True,
    )(toggle_chart_options)

    # Mantine's clamp on blur corrects what the field shows and still sends
    # the number typed, and on Enter it does not run at all. This corrects the
    # value too, whether typed or stored by a browser before the maximum
    # existed. Dash holds the callbacks that take the value as an ``Input``
    # until it has answered, but not one that reads it as ``State``, so
    # ``normalize_score_threshold_percentage`` holds the same range. A value in
    # range is returned and not ``no_update``, which would cancel the first
    # call of a callback whose only input is the value. An empty field stays
    # empty.
    clientside_callback(
        """
        (value, min, max) => {
            const number = parseFloat(value);
            return isNaN(number) ? value : Math.min(Math.max(number, min), max);
        }
        """,
        Output(ids.score_threshold_percentage, "value"),
        Input(ids.score_threshold_percentage, "value"),
        State(ids.score_threshold_percentage, "min"),
        State(ids.score_threshold_percentage, "max"),
    )


# Add Dash Mantine Component figure templates to Plotly's templates.
dmc.add_figure_templates()
