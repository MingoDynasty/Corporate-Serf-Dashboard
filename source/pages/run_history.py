"""Build the Run History page and its callbacks.

The page shows one scenario's runs: a chart of every run in a range, with
the Chart options panel beside it, and a list of the runs grouped by session.
The list has a second view, All scenarios, of each session whole. Cards in
its top row report the selected scenario's personal best and its latest run,
and hold the player's own note on it.

It never imports another page's module. Dash Pages loads each page file as
``pages.<name>``, so a second import path would make a second copy of that
module with its own state. What it shares with the Home page, the setup
surfaces and the queued notices, lives under ``source/components/``.
"""

import logging
from datetime import datetime
from typing import Any

import dash
import dash_mantine_components as dmc
from dash import (
    Input,
    NoUpdate,
    Output,
    State,
    callback,
    clientside_callback,
    dcc,
    no_update,
)

from source.app_shell import (
    RUN_EVENTS_BATCH_STORE_ID,
    RUN_TOAST_LINK_CLASS,
    RunEventBatch,
)
from source.components.chart_options import (
    SETTINGS_HELP_TEXT,
    ChartOptionsIds,
    chart_options_panel,
    chart_options_toggle,
    register_chart_options,
    settings_help_label,
)
from source.components.latest_run_card import (
    AGE_SCRIPT,
    LatestRunCardIds,
    latest_run_card,
    latest_run_card_content,
    latest_run_from_store,
)
from source.components.pb_card import PbCardIds, pb_card, register_pb_card
from source.components.queued_notices import (
    register_run_import_failure_flush,
    register_startup_playlist_warning_flush,
)
from source.components.run_delivery import RunEventsPayload, summarize_run_events
from source.components.run_history_chart import (
    CHART_MODE_DEFAULT,
    CHART_MODE_OPTIONS,
    DAY_RANGE_DEFAULT,
    DAY_RANGE_OPTIONS,
    NO_LOCAL_RUNS_PLOT_MESSAGE,
    NO_LOCAL_RUNS_PLOT_TITLE,
    NO_SCENARIO_PLOT_MESSAGE,
    NO_SCENARIO_PLOT_TITLE,
    RUN_RANGE_DEFAULT,
    RUN_RANGE_OPTIONS,
    SCORE_VS_RUN,
    build_run_history_figure,
)
from source.components.run_history_list import (
    SESSIONS_PER_LOAD,
    VIEW_ALL,
    RunListIds,
    RunListModel,
    is_session_in_progress,
    register_run_list,
    run_list_class,
    run_list_from_store,
    run_list_panel,
    run_list_stores,
)
from source.components.run_viewer_panel import (
    COLUMN_CLASS,
    RunViewerIds,
    register_run_viewer,
    run_viewer,
)
from source.components.scenario_note_card import (
    NoteCardIds,
    note_selection_ids,
    register_scenario_note_card,
    scenario_note_card,
    scenario_note_dialog,
)
from source.components.scenario_selection import (
    SELECT_HIGHLIGHT_ON_OPEN_CLASS,
    ScenarioSelectionIds,
    deep_link_selection,
    initial_scenario_options,
    playlist_filter_options,
    register_scenario_selection_clearing_filter,
)
from source.components.scenario_stats import (
    ScenarioStatsIds,
    register_scenario_stats,
    scenario_stats_panel,
)
from source.components.score_threshold import (
    normalize_score_threshold_percentage,
    score_threshold_line,
)
from source.components.setup_surfaces import setup_card_children, stats_dir_hint
from source.config.config_service import get_config
from source.kovaaks.data_service import get_high_score, is_scenario_in_database
from source.pages.page_title import page_title
from source.pages.playlist_selector import PLAYLIST_SELECTOR_PRESET
from source.plot.plot_service import (
    add_high_score_overlay,
    add_score_threshold_overlay,
    generate_empty_plot,
    generate_placeholder_plot,
)

logger = logging.getLogger(__name__)

# Every id below is this page's alone, its stores and intervals included. A
# page that holds one output of a callback has to hold every input of it, so
# two pages cannot share part of a callback. The browser also stores each
# remembered control's value under its id, so changing one of these resets
# that value for every user.
# The page's root, whose style the run list writes its width to.
PAGE_ID = "run-history-page"
RUN_EVENTS_STORE_ID = "run-history-run-events"
POLLING_INTERVAL_ID = "run-history-polling-interval"
RELATIVE_TIME_INTERVAL_ID = "run-history-relative-time-interval"
STARTUP_PLAYLIST_WARNING_INTERVAL_ID = "run-history-startup-playlist-warning-interval"
# The date the chart's ranges of days were last counted back from, as ISO
# text. It is written only when the date moves on, and the chart takes it as
# an input, which is what redraws a chart that is left open past midnight.
TODAY_STORE_ID = "run-history-today"
# The id of the newest run in the last batch the shell published, whatever
# scenario it was on. The summary store names only a run on the scenario the
# page shows, so a run on another scenario leaves it unwritten, and what
# counts every scenario's runs would never hear of that run: a session row's
# count, a divider, the latest run. This one is written for every batch.
RUN_LANDED_STORE_ID = "run-history-run-landed"
# Whether the run store's newest session is in progress. It is written only
# when the answer changes, and the run list takes it as an input, which is
# what takes "In progress" off a session nothing more is played in.
SESSION_IN_PROGRESS_STORE_ID = "run-history-session-in-progress"
# The id of the run the latest-run card reports, or None with no such run.
# The graph waits for this and its cached figure before drawing the ring,
# so a change of scenario cannot apply a new run's id to the old figure.
LATEST_RUN_STORE_ID = "run-history-latest-run"
FOLLOW_SWITCH_ID = "run-history-follow-switch"
# The chart's column, which the run viewer takes over while a run is open.
CHART_COLUMN_ID = "run-history-chart-column"
CHART_MODE_ID = "run-history-chart-mode"
RUN_RANGE_ID = "run-history-run-range"
DAY_RANGE_ID = "run-history-day-range"
# The two range selects' wrappers. A callback writes each one's class, which
# is how one of the two is hidden.
RUN_RANGE_FIELD_ID = "run-history-run-range-field"
DAY_RANGE_FIELD_ID = "run-history-day-range-field"
# The setup card's container and the stats-folder hint. No callback writes
# either on this page: its card has no Skip.
SETUP_CARD_ID = "run-history-setup-card"
STATS_DIR_HINT_ID = "run-history-stats-dir-hint"

SCENARIO_SELECTION_IDS = ScenarioSelectionIds(
    playlist_filter="run-history-playlist-filter",
    scenario_dropdown="run-history-scenario",
    deep_link="run-history-deep-link",
    playlist_table_link="run-history-playlist-table-link",
)
CHART_OPTIONS_IDS = ChartOptionsIds(
    panel="run-history-chart-options-panel",
    toggle="run-history-chart-options-toggle",
    rank_overlay="run-history-rank-overlay-switch",
    show_all_ranks="run-history-show-all-ranks-switch",
    accuracy_targets="run-history-accuracy-targets-switch",
    high_score_overlay="run-history-high-score-overlay-switch",
    typical_score_overlay="run-history-typical-score-overlay-switch",
    middle_50_overlay="run-history-middle-50-overlay-switch",
    middle_80_overlay="run-history-middle-80-overlay-switch",
    point_size="run-history-point-size",
    point_size_label="run-history-point-size-label",
    point_color="run-history-point-color",
    point_color_default="run-history-point-color-default",
    score_threshold_overlay="run-history-score-threshold-overlay-switch",
    score_threshold_percentage="run-history-score-threshold-percentage",
    graph="run-history-graph",
    cached_plot="run-history-cached-plot",
)
RUN_LIST_IDS = RunListIds(
    panel="run-history-list",
    heading="run-history-list-heading",
    view="run-history-list-view",
    expand_all="run-history-list-expand-all",
    columns_menu="run-history-list-columns",
    grid="run-history-list-grid",
    empty="run-history-list-empty",
    announcer="run-history-list-announcer",
    model="run-history-list-model",
    session_limit="run-history-list-session-limit",
    all_session_limit="run-history-list-all-session-limit",
    jump="run-history-list-jump",
    scenario_asked="run-history-list-scenario-asked",
    apply_sink="run-history-list-apply-sink",
    expand_all_sink="run-history-list-expand-all-sink",
    figures_sink="run-history-list-figures-sink",
)
RUN_VIEWER_IDS = RunViewerIds(
    column=CHART_COLUMN_ID,
    viewer="run-history-run-viewer",
    heading="run-history-run-viewer-heading",
    close="run-history-run-viewer-close",
    body="run-history-run-viewer-body",
    request="run-history-run-viewer-request",
    open="run-history-run-viewer-open",
    shown="run-history-run-viewer-shown",
    shown_sink="run-history-run-viewer-shown-sink",
    exclude="run-history-run-viewer-exclude",
    exclude_confirm="run-history-run-viewer-exclude-confirm",
    exclusion_note="run-history-run-viewer-exclusion-note",
    exclusions="run-history-run-viewer-exclusions",
)
LATEST_RUN_CARD_IDS = LatestRunCardIds(
    played_at="run-history-card-played-at",
    label="run-history-card-lead",
    time="run-history-card-time",
    time_tooltip="run-history-card-time-tooltip",
    body="run-history-card-body",
)
SCENARIO_STATS_IDS = ScenarioStatsIds(
    lead="run-history-typical-lead",
    recent_readout="run-history-typical-recency",
    relative_time_interval=RELATIVE_TIME_INTERVAL_ID,
    category_row="run-history-category-row",
    category="run-history-category",
    num_runs_row="run-history-num-runs-row",
    num_runs="run-history-num-runs",
    no_scenario="run-history-stats-no-scenario",
    run_events=RUN_EVENTS_STORE_ID,
    scenario_dropdown=SCENARIO_SELECTION_IDS.scenario_dropdown,
    playlist_filter=SCENARIO_SELECTION_IDS.playlist_filter,
    exclusions=RUN_VIEWER_IDS.exclusions,
)
# The position's ids are the ones it had in the Scenario Stats card. No browser
# remembers a value under any of them.
PB_CARD_IDS = PbCardIds(
    set_at="run-history-pb-set-at",
    label="run-history-pb-label",
    time="run-history-pb-time",
    time_tooltip="run-history-pb-time-tooltip",
    body="run-history-pb-body",
    leaderboard="run-history-pb-leaderboard",
    rank_label="run-history-position-label",
    rank="run-history-position",
    rank_updated_tooltip="run-history-position-updated-tooltip",
    rank_refresh_button="run-history-position-refresh-button",
    rank_updated_ts="run-history-position-updated-ts",
    rank_of_total="run-history-position-of-total",
    faded="run-history-pb-faded",
    pb_run="run-history-pb-run",
    open_run_field="run-history-pb-open-run-field",
    open_run="run-history-pb-open-run",
    open_run_sink="run-history-pb-open-run-sink",
    run_events=RUN_EVENTS_STORE_ID,
    scenario_dropdown=SCENARIO_SELECTION_IDS.scenario_dropdown,
    playlist_filter=SCENARIO_SELECTION_IDS.playlist_filter,
    polling_interval=POLLING_INTERVAL_ID,
    relative_time_interval=RELATIVE_TIME_INTERVAL_ID,
)
NOTE_CARD_IDS = NoteCardIds(
    card="run-history-note-card",
    shown="run-history-note-shown",
    note="run-history-note-read-state",
    edited_at="run-history-note-edited-at",
    label="run-history-note-age",
    time="run-history-note-time",
    time_tooltip="run-history-note-time-tooltip",
    text="run-history-note-text",
    edit="run-history-note-edit",
    add="run-history-note-add",
    editor="run-history-note-editor",
    draft="run-history-note-draft",
    save="run-history-note-save",
    cancel="run-history-note-cancel",
    waiting_line="run-history-note-waiting-line",
    char_count="run-history-note-count",
    error="run-history-note-error",
    save_result="run-history-note-save-result",
    dialog="run-history-note-dialog",
    dialog_state="run-history-note-dialog-state",
    question="run-history-note-question",
    keep="run-history-note-keep-editing",
    discard="run-history-note-discard",
    dialog_save="run-history-note-dialog-save",
    held="run-history-note-held",
    go="run-history-note-go",
    waiting="run-history-note-waiting",
    filter_history="run-history-note-filter-history",
    config="run-history-note-config",
    fade_sink="run-history-note-fade-sink",
    scenario_dropdown=SCENARIO_SELECTION_IDS.scenario_dropdown,
    playlist_filter=SCENARIO_SELECTION_IDS.playlist_filter,
    relative_time_interval=RELATIVE_TIME_INTERVAL_ID,
)

# The class the resize script and the zoom fit script find a graph by
# (``assets/homeGraphResize.js``, ``assets/homeGraphZoomFit.js``).
GRAPH_CLASS = "home-graph"
RANGE_FIELD_CLASS = "run-history-range-field"
RANGE_FIELD_HIDDEN_CLASS = f"{RANGE_FIELD_CLASS} run-history-range-field-hidden"

dash.register_page(
    __name__,
    path="/run-history",
    name="Run History",
    title=page_title("Run History"),
)


def _empty_plot_json(title: str, message: str) -> str:
    """Serialize an empty-state graph for the cached plot store."""
    return generate_empty_plot(title, message).to_json()


@callback(
    Output(RUN_EVENTS_STORE_ID, "data"),
    Output(RUN_LANDED_STORE_ID, "data"),
    Input(RUN_EVENTS_BATCH_STORE_ID, "data"),
    # State, not Input: a Store replays its last value, and a control flip
    # must not forward again a batch already processed. The same reason keeps
    # prevent_initial_call on: coming back to this page mounts it against the
    # batch the shell's store still holds, and a mount must not replay it.
    State(FOLLOW_SWITCH_ID, "checked"),
    State(SCENARIO_SELECTION_IDS.scenario_dropdown, "value"),
    prevent_initial_call=True,
)
def forward_run_events(
    batch: RunEventBatch | None,
    follow_newly_played: bool,
    selected_scenario: str | None,
) -> tuple[RunEventsPayload | NoUpdate, str | NoUpdate]:
    """Forward the shell's run-event batch as one summary for this page.

    The summary names the scenario the page should now show: the one last
    played while Follow is on, and the selected one otherwise. This callback
    writes neither dropdown. The selection callback reads the summary and
    moves them, so the chart, which waits on both, is rebuilt once per batch.

    The second output is the id of the batch's newest run, written whether or
    not there is a summary. Both are written in this one answer on purpose.
    What rebuilds on the second also reads the scenario dropdown, and Dash
    holds a callback back only for a writer that is already queued. Written
    together, the selection callback is queued for the summary when the run
    list is queued for the run, so the list waits for the selection to move
    and is built once, for the scenario the page ends up on.
    """
    if not batch or not batch["runs"]:
        return no_update, no_update
    _target_scenario, run_events = summarize_run_events(
        batch,
        selected_scenario,
        follow_newly_played,
    )
    return (
        no_update if run_events is None else run_events,
        batch["runs"][-1]["run_id"],
    )


register_run_import_failure_flush(POLLING_INTERVAL_ID)
register_scenario_stats(SCENARIO_STATS_IDS)
register_pb_card(PB_CARD_IDS)


def _today_text() -> str:
    """Return the app's own date as the ISO text the date store holds."""
    return datetime.now().date().isoformat()


@callback(
    Output(TODAY_STORE_ID, "data"),
    Input(RELATIVE_TIME_INTERVAL_ID, "n_intervals"),
    State(TODAY_STORE_ID, "data"),
    # The layout draws the store with the date already in it. A call on load
    # would write nothing, and the first chart would be held for its answer.
    prevent_initial_call=True,
)
def advance_today(_n_intervals: int, held_date: str) -> str | NoUpdate:
    """Write the app's date to the page once it is no longer the one held.

    A range of days counts back from today, so a point leaves the chart at
    midnight, and nothing a user does at midnight redraws a chart that is
    left open. The chart takes this store as an input, so this write is what
    redraws it, within one tick of the date moving on. A tick inside the same
    date writes nothing, so a tick alone never rebuilds the chart.

    The date is the server's, read as the chart reads it. A date taken from
    the browser's clock could move on when the chart's own had not.
    """
    today = _today_text()
    return no_update if today == held_date else today


@callback(
    Output(SESSION_IN_PROGRESS_STORE_ID, "data"),
    Input(RELATIVE_TIME_INTERVAL_ID, "n_intervals"),
    # A run that lands can start a session or reopen one. Taking it here puts
    # this callback in the queue with the run list, which then waits for this
    # answer and is built once per run, not once for the run and again on the
    # next tick.
    Input(RUN_LANDED_STORE_ID, "data"),
    State(SESSION_IN_PROGRESS_STORE_ID, "data"),
    # The layout draws the store with the answer already in it, as it does
    # the date.
    prevent_initial_call=True,
)
def track_session_in_progress(
    _n_intervals: int, _run_landed: str | None, held_answer: bool
) -> bool | NoUpdate:
    """Write whether a session is in progress, once that is no longer what is held.

    A session is in progress until 30 minutes after its last run, and nothing
    happens at that moment: no run lands and no control changes. The run
    list takes this store as an input, so this write is what clears
    "In progress", within one tick. A tick that finds the same answer writes
    nothing, so a tick alone never rebuilds the list.

    The answer is the app's own, from its own clock. A browser's clock can be
    in another time zone than the stats files were written in.
    """
    in_progress = is_session_in_progress(datetime.now())
    return no_update if in_progress == held_answer else in_progress


@callback(
    Output(RUN_LIST_IDS.model, "data"),
    Output(RUN_LIST_IDS.heading, "children"),
    Output(RUN_LIST_IDS.empty, "children"),
    Output(RUN_LIST_IDS.panel, "className"),
    # The view, and each view's count of loaded sessions. A jump writes the
    # view and All scenarios' count in one answer, both plain outputs, so
    # Dash holds this callback until both are in and builds the tree once.
    Input(RUN_LIST_IDS.view, "value"),
    Input(SCENARIO_SELECTION_IDS.scenario_dropdown, "value"),
    # Any run, on any scenario: a session row counts all of a session's runs.
    # The list is still built from the run store and never from the batch.
    Input(RUN_LANDED_STORE_ID, "data"),
    Input(RUN_LIST_IDS.session_limit, "data"),
    Input(RUN_LIST_IDS.all_session_limit, "data"),
    # A change to the percentage marks every run again, at once.
    Input(CHART_OPTIONS_IDS.score_threshold_percentage, "value"),
    # The next two are read for nothing but their change. A session's name
    # leaves the year out only while it is this year's, and "In progress"
    # ends with no run landing.
    Input(TODAY_STORE_ID, "data"),
    Input(SESSION_IN_PROGRESS_STORE_ID, "data"),
    # Read for nothing but its change: a run excluded or included again.
    Input(RUN_VIEWER_IDS.exclusions, "data"),
)
def build_run_list_rows(  # noqa: PLR0913
    view: str,
    selected_scenario: str | None,
    _run_landed: str | None,
    session_limit: int,
    all_session_limit: int,
    score_threshold_percentage: float | str | None,
    _held_date: str,
    _held_in_progress: bool,
    _exclusions: dict | None = None,
) -> tuple[RunListModel, str, str | None, str]:
    """Build the run list's rows in the view on screen, from the run store.

    Under This scenario the rows are the selected scenario's. Under All
    scenarios they are every session's, and the selected scenario's rows are
    marked. Returns the rows and what the script needs with them, the
    heading line, the text shown when there is nothing to list, and the
    list's class, which is how that text takes the grid's place.
    """
    limit = all_session_limit if view == VIEW_ALL else session_limit
    model = run_list_from_store(
        view,
        selected_scenario,
        limit or SESSIONS_PER_LOAD,
        score_threshold_percentage,
        datetime.now(),
    )
    return model, model["heading"], model["empty"], run_list_class(model)


@callback(
    Output(LATEST_RUN_CARD_IDS.played_at, "data"),
    Output(LATEST_RUN_CARD_IDS.body, "children"),
    Output(LATEST_RUN_STORE_ID, "data"),
    # A run on another scenario can change which session the card's run is
    # in: a new session makes the old one "last" or older. It leaves the
    # ring's id alone, so a chart the run did not change keeps its zoom.
    Input(RUN_LANDED_STORE_ID, "data"),
    Input(SCENARIO_SELECTION_IDS.scenario_dropdown, "value"),
    # The percentage decides the badge of a run that is not a new PB.
    Input(CHART_OPTIONS_IDS.score_threshold_percentage, "value"),
    # The next two are read for nothing but their change. "This session"
    # becomes "last session" with no run landing, and an older session's
    # name leaves its year out only while it is this year's.
    Input(SESSION_IN_PROGRESS_STORE_ID, "data"),
    Input(TODAY_STORE_ID, "data"),
    State(LATEST_RUN_STORE_ID, "data"),
    # Read for nothing but its change: an excluded run leaves the typical
    # score the card measures against.
    Input(RUN_VIEWER_IDS.exclusions, "data"),
)
def show_latest_run(  # noqa: PLR0913
    _run_landed: str | None,
    selected_scenario: str | None,
    score_threshold_percentage: float | str | None,
    _held_in_progress: bool,
    _held_date: str,
    held_latest_run: str | None,
    _exclusions: dict | None = None,
) -> tuple[float | None, list[Any], str | None | NoUpdate]:
    """Write what the latest-run card shows, from the run store.

    The card reports the selected scenario's latest run. The page load runs
    it, so the card is right with no new run. It takes the scenario dropdown
    and the session store, both written by callbacks a run that lands also
    calls, so it waits for them and writes the card once per batch, for the
    scenario the page ends up on.

    The first output is when the run ended, which a script words as its age.
    The last is the id of the card's run, which the chart's ring also marks,
    or ``None`` when the selection has no run. It is written only when it is
    another run than the one held.
    The graph takes that store as an input, so writing the same id again
    would restyle a chart that nothing had changed.
    """
    shown, newest_run_id = latest_run_from_store(
        selected_scenario, score_threshold_percentage, datetime.now()
    )
    selected_run_id = shown.run_id if shown is not None else None
    return (
        *latest_run_card_content(
            shown, selected_scenario, store_has_runs=newest_run_id is not None
        ),
        no_update if selected_run_id == held_latest_run else selected_run_id,
    )


clientside_callback(
    AGE_SCRIPT,
    Output(LATEST_RUN_CARD_IDS.label, "hidden"),
    Output(LATEST_RUN_CARD_IDS.time, "children"),
    Output(LATEST_RUN_CARD_IDS.time_tooltip, "label"),
    Input(LATEST_RUN_CARD_IDS.played_at, "data"),
    Input(RELATIVE_TIME_INTERVAL_ID, "n_intervals"),
)


@callback(
    Output(CHART_OPTIONS_IDS.cached_plot, "data"),
    # Read for nothing but its change: a run that lands on the scenario the
    # page shows is what redraws the chart with it.
    Input(RUN_EVENTS_STORE_ID, "data"),
    Input(SCENARIO_SELECTION_IDS.scenario_dropdown, "value"),
    # An Input, so the rank lines follow the filter at once. A playlist's
    # ladder is drawn from the filter's value, and a chart that kept the old
    # ladder after the filter changed would read as a bug.
    Input(SCENARIO_SELECTION_IDS.playlist_filter, "value"),
    Input(CHART_MODE_ID, "value"),
    Input(RUN_RANGE_ID, "value"),
    Input(DAY_RANGE_ID, "value"),
    # Read for nothing but its change. A range of days counts back from
    # today, and on a page that is left open no other input changes at
    # midnight, so without this the chart would keep the day that left.
    Input(TODAY_STORE_ID, "data"),
    Input(CHART_OPTIONS_IDS.rank_overlay, "checked"),
    Input(CHART_OPTIONS_IDS.show_all_ranks, "checked"),
    Input(CHART_OPTIONS_IDS.accuracy_targets, "checked"),
    Input(CHART_OPTIONS_IDS.high_score_overlay, "checked"),
    Input(CHART_OPTIONS_IDS.typical_score_overlay, "checked"),
    Input(CHART_OPTIONS_IDS.middle_50_overlay, "checked"),
    Input(CHART_OPTIONS_IDS.middle_80_overlay, "checked"),
    Input(CHART_OPTIONS_IDS.score_threshold_overlay, "checked"),
    Input(CHART_OPTIONS_IDS.score_threshold_percentage, "value"),
    # Read for nothing but its change: a run excluded or included again.
    Input(RUN_VIEWER_IDS.exclusions, "data"),
)
def generate_graph(  # noqa: PLR0913
    _run_events: RunEventsPayload | None,
    selected_scenario: str | None,
    selected_playlist: str | None,
    chart_mode: str,
    run_range: str,
    day_range: str,
    _held_date: str,
    rank_overlay_switch: bool,
    show_all_ranks_switch: bool,
    accuracy_targets_switch: bool,
    high_score_overlay_switch: bool,
    typical_score_overlay_switch: bool,
    middle_50_overlay_switch: bool,
    middle_80_overlay_switch: bool,
    score_threshold_overlay_switch: bool,
    score_threshold_percentage: float | str | None,
    _exclusions: dict | None = None,
) -> str:
    """Build the chart, and return the figure serialized to JSON.

    The page load runs it, which is what draws the first chart.
    """
    if not selected_scenario:
        return _empty_plot_json(NO_SCENARIO_PLOT_TITLE, NO_SCENARIO_PLOT_MESSAGE)

    if not is_scenario_in_database(selected_scenario):
        logger.warning('No scenario data found for: "%s"', selected_scenario)
        return _empty_plot_json(NO_LOCAL_RUNS_PLOT_TITLE, NO_LOCAL_RUNS_PLOT_MESSAGE)

    plot, supports_overlays = build_run_history_figure(
        chart_mode,
        selected_scenario,
        run_range,
        day_range,
        rank_overlay_switch,
        show_all_ranks_switch,
        selected_playlist,
        datetime.now().date(),
        typical_score_switch=typical_score_overlay_switch,
        middle_50_switch=middle_50_overlay_switch,
        middle_80_switch=middle_80_overlay_switch,
        accuracy_targets_switch=accuracy_targets_switch,
    )

    if supports_overlays:
        high_score = get_high_score(selected_scenario)
        if high_score_overlay_switch:
            plot = add_high_score_overlay(plot, high_score)

        score_threshold_goal_percentage = normalize_score_threshold_percentage(
            score_threshold_percentage
        )
        if score_threshold_overlay_switch and score_threshold_goal_percentage:
            score_threshold = score_threshold_line(
                selected_scenario,
                high_score,
                score_threshold_goal_percentage,
            )
            plot = add_score_threshold_overlay(plot, score_threshold)
    return plot.to_json()


# Which range select shows: the one in runs under Score vs Run, and the one
# in days under the other two modes.
_SHOW_RANGE_FOR_MODE_SCRIPT = f"""
    (mode) => {{
        const inRuns = mode === "{SCORE_VS_RUN}";
        return [
            inRuns ? "{RANGE_FIELD_CLASS}" : "{RANGE_FIELD_HIDDEN_CLASS}",
            inRuns ? "{RANGE_FIELD_HIDDEN_CLASS}" : "{RANGE_FIELD_CLASS}",
        ];
    }}
    """

clientside_callback(
    _SHOW_RANGE_FOR_MODE_SCRIPT,
    Output(RUN_RANGE_FIELD_ID, "className"),
    Output(DAY_RANGE_FIELD_ID, "className"),
    Input(CHART_MODE_ID, "value"),
)

register_chart_options(CHART_OPTIONS_IDS, latest_run=LATEST_RUN_STORE_ID)
register_run_list(RUN_LIST_IDS, follow_switch=FOLLOW_SWITCH_ID, page=PAGE_ID)
register_startup_playlist_warning_flush(STARTUP_PLAYLIST_WARNING_INTERVAL_ID)
register_scenario_selection_clearing_filter(
    SCENARIO_SELECTION_IDS,
    run_events=RUN_EVENTS_STORE_ID,
    follow_switch=FOLLOW_SWITCH_ID,
    run_landed=RUN_LANDED_STORE_ID,
    scenario_asked=RUN_LIST_IDS.scenario_asked,
    note=note_selection_ids(NOTE_CARD_IDS),
)
register_scenario_note_card(NOTE_CARD_IDS)
register_run_viewer(
    RUN_VIEWER_IDS,
    scenario_dropdown=SCENARIO_SELECTION_IDS.scenario_dropdown,
    score_threshold_percentage=CHART_OPTIONS_IDS.score_threshold_percentage,
)


def _range_select(
    select_id: str,
    options: list[dict[str, str]],
    default: str,
) -> dmc.Select:
    """Build one of the chart's two range selects.

    Its options carry their unit, so it needs no visible label and takes its
    name from ``aria-label``.
    """
    return dmc.Select(
        allowDeselect=False,
        checkIconPosition="right",
        data=options,
        id=select_id,
        persistence=True,
        # The same on every visit. The browser stores the choice against the
        # value the layout was drawn with, and discards it when a later visit
        # draws another.
        value=default,
        w="10.5rem",
        **{"aria-label": "Range"},
    )


def _dropdown_column(playlist_code: str | None) -> dmc.Box:
    """Build the playlist filter over the scenario dropdown.

    Each Select keeps its own label, which names its input. The link and the
    switch come after the Select, and the stylesheet places them on the
    label's line, beside the label. Inside the label they would join the
    name a screen reader gives the dropdown.
    """
    return dmc.Box(
        className="run-history-dropdown-column",
        children=[
            dmc.Box(
                [
                    dmc.Select(
                        **PLAYLIST_SELECTOR_PRESET,
                        allowDeselect=False,
                        autoSelectOnBlur=True,
                        classNames={"input": SELECT_HIGHLIGHT_ON_OPEN_CLASS},
                        clearable=True,
                        data=playlist_filter_options(playlist_code),
                        id=SCENARIO_SELECTION_IDS.playlist_filter,
                        label="Playlist filter",
                        persistence=True,
                        # Never the query parameter, and never omitted. Dash
                        # pins a remembered value to the layout value it was
                        # set against and discards it when a later visit
                        # draws a different one, so a default that varies by
                        # visit would retire the memory. The selection
                        # callback applies the query parameter instead.
                        # Explicit ``None`` because an omitted prop is
                        # ``undefined``, which does not match what a browser
                        # already stored.
                        value=None,
                    ),
                    dmc.Box(
                        className="run-history-playlist-table-link",
                        id=SCENARIO_SELECTION_IDS.playlist_table_link,
                    ),
                ],
                className="run-history-playlist-field",
            ),
            dmc.Box(
                [
                    dmc.Select(
                        allowDeselect=False,
                        autoSelectOnBlur=True,
                        checkIconPosition="right",
                        classNames={"input": SELECT_HIGHLIGHT_ON_OPEN_CLASS},
                        data=initial_scenario_options(playlist_code),
                        id=SCENARIO_SELECTION_IDS.scenario_dropdown,
                        label="Selected scenario",
                        maxDropdownHeight="75vh",
                        persistence=True,
                        placeholder="Select a scenario",
                        scrollAreaProps={"type": "auto"},
                        searchable=True,
                        # Constant on every visit, for the reason the playlist
                        # filter's default gives.
                        value=None,
                    ),
                    # Selection behavior, not chart presentation: it decides
                    # what the selector does when a new run lands, so it sits
                    # under the selector and not in the Chart options panel.
                    # Small, with a 16px help icon, so the line it adds to
                    # the dropdowns' column is 16px tall.
                    dmc.Switch(
                        className="run-history-follow-switch",
                        id=FOLLOW_SWITCH_ID,
                        labelPosition="right",
                        label=settings_help_label(
                            "Follow newly played scenario",
                            SETTINGS_HELP_TEXT["automatically-change-scenario"],
                            icon_size=16,
                        ),
                        checked=True,
                        persistence=True,
                        size="xs",
                    ),
                ],
                className="run-history-scenario-field",
            ),
        ],
    )


def _top_row(playlist_code: str | None) -> dmc.Box:
    """Build the selectors, note and score cards above the chart.

    The first column holds the dropdowns, the scenario note card, then
    Scenario Stats and the PB card in a pair at its right end. The second
    holds the latest-run card at its own fixed width, beside the PB card.
    """
    return dmc.Box(
        className="run-history-top-row",
        children=[
            dmc.Box(
                [
                    _dropdown_column(playlist_code),
                    scenario_note_card(
                        NOTE_CARD_IDS, toast_link_class=RUN_TOAST_LINK_CLASS
                    ),
                    dmc.Box(
                        [
                            scenario_stats_panel(SCENARIO_STATS_IDS),
                            pb_card(PB_CARD_IDS),
                        ],
                        className="run-history-score-pair",
                    ),
                ],
                className="run-history-top-row-left",
            ),
            latest_run_card(LATEST_RUN_CARD_IDS),
        ],
    )


def _chart_column() -> dmc.Box:
    """Build the chart's column: its header, then the graph beside its panel.

    The run viewer is the column's last child. While a run is open, the
    column's class hides everything else in it, and keeps it mounted.
    """
    return dmc.Box(
        id=CHART_COLUMN_ID,
        className=COLUMN_CLASS,
        children=[
            dmc.Box(
                className="run-history-chart-header",
                children=[
                    dmc.SegmentedControl(
                        data=CHART_MODE_OPTIONS,
                        id=CHART_MODE_ID,
                        persistence=True,
                        radius="sm",
                        size="sm",
                        value=CHART_MODE_DEFAULT,
                        **{"aria-label": "Chart mode"},
                    ),
                    # Both range selects are always in the layout, and the one
                    # the mode does not use is hidden by a class. Each is
                    # remembered on its own, and a control that is taken out
                    # of the layout stops being an input of the chart
                    # callback. They are two controls and not one because a
                    # remembered control's default cannot change with the
                    # mode.
                    dmc.Box(
                        _range_select(
                            RUN_RANGE_ID, RUN_RANGE_OPTIONS, RUN_RANGE_DEFAULT
                        ),
                        className=RANGE_FIELD_CLASS,
                        id=RUN_RANGE_FIELD_ID,
                    ),
                    dmc.Box(
                        _range_select(
                            DAY_RANGE_ID, DAY_RANGE_OPTIONS, DAY_RANGE_DEFAULT
                        ),
                        className=RANGE_FIELD_HIDDEN_CLASS,
                        id=DAY_RANGE_FIELD_ID,
                    ),
                    chart_options_toggle(CHART_OPTIONS_IDS),
                ],
            ),
            # The wrapper is the box the panel's stacking threshold measures:
            # a container query cannot match on the element that declares the
            # container, so the row carrying the layout sits inside it.
            dmc.Box(
                className="run-history-chart-area",
                children=dmc.Box(
                    className="home-chart-row",
                    children=[
                        dcc.Graph(
                            id=CHART_OPTIONS_IDS.graph,
                            figure=generate_placeholder_plot().to_plotly_json(),
                            className=GRAPH_CLASS,
                            # Redraw the plot whenever its container resizes,
                            # not just on window resize.
                            responsive=True,
                        ),
                        chart_options_panel(CHART_OPTIONS_IDS),
                    ],
                ),
            ),
            run_viewer(
                RUN_VIEWER_IDS,
                return_focus=CHART_MODE_ID,
                card_return_focus=PB_CARD_IDS.open_run,
            ),
        ],
    )


def layout(
    scenario: str | None = None,
    playlist_code: str | None = None,
    **_kwargs: str | list[str],
) -> dmc.Box:
    """Build the Run History page.

    ``scenario`` and ``playlist_code`` are the two query parameters the page
    reads. ``**_kwargs`` takes any other, which Dash would otherwise refuse:
    a link may carry one only to make its address differ from the last.
    """
    config = get_config()
    return dmc.Box(
        id=PAGE_ID,
        className="run-history-page",
        children=[
            dcc.Store(id=RUN_EVENTS_STORE_ID),
            dcc.Store(
                id=SCENARIO_SELECTION_IDS.deep_link,
                data=deep_link_selection(scenario, playlist_code),
            ),
            # Holds the unstyled figure, so a theme or point change restyles
            # it without rebuilding it.
            dcc.Store(
                id=CHART_OPTIONS_IDS.cached_plot,
                data=generate_placeholder_plot().to_json(),
            ),
            # The date the page is drawn on. Without it the first tick would
            # find no date held, write one, and rebuild a chart just drawn.
            dcc.Store(id=TODAY_STORE_ID, data=_today_text()),
            dcc.Store(id=RUN_LANDED_STORE_ID),
            dcc.Store(id=LATEST_RUN_STORE_ID),
            # Drawn with the answer already in it, for the reason the date
            # is: the first tick would otherwise write it and rebuild a list
            # just drawn.
            dcc.Store(
                id=SESSION_IN_PROGRESS_STORE_ID,
                data=is_session_in_progress(datetime.now()),
            ),
            *run_list_stores(RUN_LIST_IDS),
            dcc.Interval(
                id=STARTUP_PLAYLIST_WARNING_INTERVAL_ID,
                interval=250,
                n_intervals=0,
                max_intervals=1,
            ),
            dcc.Interval(
                id=POLLING_INTERVAL_ID,
                interval=config.polling_interval,
                n_intervals=0,
            ),
            # A 30-second tick of its own for the relative times, the two
            # cards' ages, so how often they are reworded never depends on how
            # often the page polls for data.
            dcc.Interval(
                id=RELATIVE_TIME_INTERVAL_ID,
                interval=30_000,
                n_intervals=0,
            ),
            *stats_dir_hint(STATS_DIR_HINT_ID),
            # With no runs to read, the page says why in place. The account
            # offer is left to the landing page: it explains nothing about an
            # empty chart.
            dmc.Box(
                id=SETUP_CARD_ID,
                children=setup_card_children(offer_account=False),
            ),
            _top_row(playlist_code),
            scenario_note_dialog(NOTE_CARD_IDS),
            dmc.Box(
                className="run-history-columns",
                children=[
                    _chart_column(),
                    dmc.Box(
                        run_list_panel(RUN_LIST_IDS),
                        className="run-history-list-column",
                    ),
                ],
            ),
        ],
    )
