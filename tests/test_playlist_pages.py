import copy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import dash
import dash_mantine_components as dmc
import pytest
from dash import dcc, html, no_update
from dash._callback import (
    GLOBAL_CALLBACK_LIST,
    GLOBAL_CALLBACK_MAP,
    GLOBAL_INLINE_SCRIPTS,
)
from dash.exceptions import PreventUpdate

from source.config import settings_service
from source.kovaaks import data_service, playlist_scenarios_service
from source.kovaaks import percentile_warmup_service as warmup
from source.kovaaks.data_models import PlaylistData, Rank, Scenario
from source.kovaaks.percentile_warmup_service import PercentileWarmupSnapshot
from source.kovaaks.scenario_groups import ScenarioGroup
from source.utilities.store_schema import UnsupportedSchemaError
from tests.rendered_text import rendered_text

dash.Dash(__name__, use_pages=True, pages_folder="")

from source.pages import (  # noqa: E402
    aim_training_journey,
    playlist_scenarios,
    playlists,
)
from source.pages.playlist_selector import PLAYLIST_SELECTOR_SIZING  # noqa: E402


def test_playlists_overview_name_cell_click_routes_to_playlist():
    assert playlists.route_to_clicked_playlist(
        {"rowId": "KovaaKsTestCode", "colId": "name", "rowIndex": 0}
    ) == ("/playlists/KovaaKsTestCode")


def test_playlists_overview_only_the_name_cell_navigates():
    other_columns = [
        column["field"]
        for column in playlists.TABLE_COLUMN_DEFS
        if column["field"] != playlists.PLAYLIST_COLUMN_ID
    ]

    # Every other cell's text can be selected, and a double-click to select
    # it is two clicks on the cell, so none of them may open the playlist.
    assert len(other_columns) == len(playlists.TABLE_COLUMN_DEFS) - 1
    for column_id in other_columns:
        assert (
            playlists.route_to_clicked_playlist(
                {"rowId": "KovaaKsTestCode", "colId": column_id}
            )
            is no_update
        ), column_id


def test_playlists_overview_cell_click_ignores_malformed_payloads():
    assert playlists.route_to_clicked_playlist(None) is no_update
    assert playlists.route_to_clicked_playlist({"colId": "name"}) is no_update
    assert playlists.route_to_clicked_playlist({"rowId": "Code"}) is no_update
    assert (
        playlists.route_to_clicked_playlist({"rowId": "", "colId": "name"}) is no_update
    )
    assert (
        playlists.route_to_clicked_playlist({"rowId": 3, "colId": "name"}) is no_update
    )


def test_playlists_overview_visibility_cell_click_does_not_navigate():
    assert (
        playlists.route_to_clicked_playlist(
            {"rowId": "KovaaKsTestCode", "colId": playlists.VISIBILITY_COLUMN_ID}
        )
        is no_update
    )


def _trigger(monkeypatch, triggered_id):
    monkeypatch.setattr(
        playlists,
        "ctx",
        SimpleNamespace(triggered_id=triggered_id),
    )


def _registry_writes(patch) -> dict[str, str | None]:
    """Read a per-key ``dash.Patch`` as the assignments it will apply."""
    if patch is no_update:
        return {}
    return {
        operation["location"][0]: operation["params"]["value"]
        for operation in patch._operations
    }


def _warmup_snapshot(
    *,
    queued_names=(),
    in_flight=None,
    remaining_count=0,
    paused_until=None,
    fatal_state=None,
    enqueue_generation=0,
    recent_pace_seconds=None,
    starting=False,
):
    return PercentileWarmupSnapshot(
        queued_names=queued_names,
        in_flight=in_flight,
        remaining_count=remaining_count,
        paused_until=paused_until,
        backoff_seconds=None,
        fatal_state=fatal_state,
        enqueue_generation=enqueue_generation,
        recent_pace_seconds=recent_pace_seconds,
        starting=starting,
    )


def test_playlists_overview_page_loads_rows(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-mounted")
    # A configured username is what leaves the status slot empty: percentiles
    # are available, so the page has nothing to say about them.
    settings_service.save_settings({"kovaaks_username": "MingoDynasty"})
    expected_rows = [{"name": "Voltaic Benchmarks", "code": "KovaaKsTestCode"}]
    seen_include_hidden = []

    def fake_build(include_hidden=False, *, record_activity=True):
        seen_include_hidden.append((include_hidden, record_activity))
        return expected_rows

    monkeypatch.setattr(playlists, "build_playlist_overview_rows", fake_build)

    rows, status, *_ = playlists.load_playlist_overview_rows(True, False, None, 0, 0)

    assert rows == expected_rows
    assert status == ""
    assert seen_include_hidden == [(False, True)]


def test_playlists_overview_show_hidden_switch_includes_hidden_rows(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-show-hidden")
    seen_include_hidden = []

    def fake_build(include_hidden=False, *, record_activity=True):
        seen_include_hidden.append((include_hidden, record_activity))
        return [{"code": "KovaaKsTestCode", "hidden": True}]

    monkeypatch.setattr(playlists, "build_playlist_overview_rows", fake_build)

    rows, _status, *_ = playlists.load_playlist_overview_rows(True, True, None, 0, 0)

    assert seen_include_hidden == [(True, True)]
    assert rows[0]["hidden"] is True


def test_playlists_overview_visibility_click_toggles_and_bumps_refresh(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-grid")
    toggled = []
    enqueued = []

    def show_on_toggle(code):
        toggled.append(code)
        return True

    monkeypatch.setattr(playlists, "toggle_playlist_visibility", show_on_toggle)
    monkeypatch.setattr(
        playlists,
        "enqueue_playlist_percentile_warmup",
        enqueued.append,
    )
    notifications, hidden, patch, rows_refresh = playlists.update_playlist_visibility(
        {"rowId": "KovaaKsTestCode", "colId": playlists.VISIBILITY_COLUMN_ID},
        7,
        {},
    )

    assert toggled == ["KovaaKsTestCode"]
    assert (hidden, patch) == (no_update, no_update)
    assert enqueued == ["KovaaKsTestCode"]
    assert notifications is no_update
    assert rows_refresh == 8


def test_playlists_overview_non_visibility_click_changes_nothing(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-grid")
    monkeypatch.setattr(
        playlists,
        "toggle_playlist_visibility",
        lambda _code: pytest.fail("navigation clicks must not toggle visibility"),
    )

    notifications, hidden, patch, rows_refresh = playlists.update_playlist_visibility(
        {"rowId": "KovaaKsTestCode", "colId": "name"},
        0,
        {},
    )

    assert notifications is no_update
    assert (hidden, patch) == (no_update, no_update)
    assert rows_refresh is no_update


def test_playlists_overview_visibility_callback_ignores_phantom_initial_fire(
    monkeypatch,
):
    _trigger(monkeypatch, None)
    monkeypatch.setattr(
        playlists,
        "toggle_playlist_visibility",
        lambda _code: pytest.fail("phantom initial fire must not toggle visibility"),
    )

    assert playlists.update_playlist_visibility(None, 3, {}) == (
        no_update,
        no_update,
        no_update,
        no_update,
    )


def test_poll_stays_armed_while_the_worker_is_starting(monkeypatch):
    """A start that has not published its worker yet must not read as idle.

    The settings save that first supplies a username begins the slow unlocked
    enumeration; an import or unhide parks its code and bumps
    playlists-rows-refresh; the row callback that fires then asks for warmup
    state before the worker exists. Disarming the interval there would mean
    nothing ever observes the generation bump that publication and the parked
    drain go on to produce, leaving the page on stale percentiles.

    Deliberately exercises the real get_percentile_warmup_state rather than a
    stubbed snapshot: the defect lived in that function ignoring the module's
    starting flag, which a stub would have hidden.
    """
    monkeypatch.setattr(warmup, "_worker", None)
    monkeypatch.setattr(warmup, "_worker_starting", True)

    disabled, status, generation = playlists._playlist_overview_warmup_state(0)

    assert disabled is False
    # No worker means no counts yet, so the strip stays silent while the
    # interval keeps polling for the publication.
    assert status == ""
    assert generation == 0


def test_worker_idle_then_unhide_rearms_live_refresh(monkeypatch):
    state = [_warmup_snapshot()]
    monkeypatch.setattr(playlists, "get_percentile_warmup_state", lambda: state[0])

    disabled, status, generation = playlists._playlist_overview_warmup_state(0)
    assert disabled is True
    assert status == ""
    assert generation == 0

    _trigger(monkeypatch, "playlists-overview-grid")
    monkeypatch.setattr(playlists, "toggle_playlist_visibility", lambda _code: True)

    def enqueue(_code):
        state[0] = _warmup_snapshot(
            queued_names=("Scenario",),
            remaining_count=1,
            enqueue_generation=1,
        )
        return 1

    monkeypatch.setattr(playlists, "enqueue_playlist_percentile_warmup", enqueue)
    *_notifications, rows_refresh = playlists.update_playlist_visibility(
        {"rowId": "KovaaKsTestCode", "colId": playlists.VISIBILITY_COLUMN_ID},
        0,
        {},
    )

    disabled, status, generation = playlists._playlist_overview_warmup_state(0)
    assert rows_refresh == 1
    assert disabled is False
    assert status == "Updating percentile data: 1 remaining"
    assert generation == 1


def test_older_warmup_generation_cannot_disable_newer_rearm(monkeypatch):
    monkeypatch.setattr(
        playlists,
        "get_percentile_warmup_state",
        lambda: _warmup_snapshot(enqueue_generation=2),
    )

    disabled, status, generation = playlists._playlist_overview_warmup_state(3)

    assert disabled is False
    assert status is no_update
    assert generation == 3


def test_warmup_status_formats_eta_pause_and_fatal_state(monkeypatch):
    state = [
        _warmup_snapshot(
            queued_names=("A", "B", "C"),
            remaining_count=3,
            enqueue_generation=1,
            recent_pace_seconds=50,
        )
    ]
    monkeypatch.setattr(playlists, "get_percentile_warmup_state", lambda: state[0])

    disabled, status, _generation = playlists._playlist_overview_warmup_state(0)
    assert disabled is False
    assert status == "Updating percentile data: 3 remaining (~3 min)"

    state[0] = _warmup_snapshot(
        queued_names=("A",),
        remaining_count=1,
        paused_until=datetime.now(UTC) + timedelta(minutes=2),
        enqueue_generation=1,
    )
    _disabled, status, _generation = playlists._playlist_overview_warmup_state(1)
    assert status == (
        "Updating percentile data: 1 remaining · paused until "
        f"{playlists._format_retry_time(state[0])}"
    )

    state[0] = _warmup_snapshot(fatal_state="unknown username")
    disabled, status, _generation = playlists._playlist_overview_warmup_state(0)
    assert disabled is True
    assert status == "Percentile update stopped: unknown username"


def test_interval_rebuild_does_not_record_interactive_activity(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-warmup-interval")
    settings_service.save_settings({"kovaaks_username": "MingoDynasty"})
    seen_record_activity = []

    def fake_build(include_hidden=False, *, record_activity=True):
        seen_record_activity.append(record_activity)
        return [{"code": "KovaaKsTestCode"}]

    monkeypatch.setattr(playlists, "build_playlist_overview_rows", fake_build)

    rows, status, *_ = playlists.load_playlist_overview_rows(True, False, 0, 1, 0)

    assert rows == [{"code": "KovaaKsTestCode"}]
    assert status == ""
    assert seen_record_activity == [False]


def test_final_in_flight_item_keeps_interval_enabled_until_last_rebuild(monkeypatch):
    state = [
        _warmup_snapshot(
            in_flight="Final",
            remaining_count=1,
            enqueue_generation=1,
        )
    ]
    _trigger(monkeypatch, "playlists-overview-warmup-interval")
    events = []
    cache_write_complete = [False]

    def get_state():
        events.append("snapshot")
        return state[0]

    monkeypatch.setattr(playlists, "get_percentile_warmup_state", get_state)

    def build_after_write(include_hidden=False, *, record_activity=True):
        events.append("build")
        assert record_activity is False
        percentile = "ready" if cache_write_complete[0] else "stale"
        return [{"code": "KovaaKsTestCode", "percentile": percentile}]

    monkeypatch.setattr(
        playlists,
        "build_playlist_overview_rows",
        build_after_write,
    )

    rows, _status, disabled, _warmup_status, generation, _grid_options = (
        playlists.load_playlist_overview_rows(True, False, 0, 1, 1)
    )
    assert rows[0]["percentile"] == "stale"
    assert disabled is False
    assert events == ["snapshot", "build"]

    cache_write_complete[0] = True
    state[0] = _warmup_snapshot(enqueue_generation=1)
    events.clear()
    rows, _status, disabled, *_ = playlists.load_playlist_overview_rows(
        True, False, 0, 2, generation
    )

    assert rows[0]["percentile"] == "ready"
    assert disabled is True
    assert events == ["snapshot", "build"]


def _empty_table_reason(grid_options):
    """Flatten the reason a callback gives the table for having no rows."""
    [operation] = grid_options.to_plotly_json()["operations"]
    assert operation["operation"] == "Assign"
    assert operation["location"] == ["noRowsOverlayComponentParams"]
    return rendered_text(operation["params"]["value"]["message"])


def test_playlists_overview_page_reports_empty_database(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-mounted")
    monkeypatch.setattr(
        playlists,
        "build_playlist_overview_rows",
        lambda include_hidden=False, *, record_activity=True: [],
    )

    rows, status, *_, grid_options = playlists.load_playlist_overview_rows(
        True, False, None, 0, 0
    )

    assert rows == []
    # No username is stored here, but a table with no rows has no percentiles
    # to be missing.
    assert status == ""
    assert _empty_table_reason(grid_options) == "No playlists are loaded."


def test_playlists_overview_page_reports_all_hidden(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-mounted")
    monkeypatch.setattr(
        playlists,
        "build_playlist_overview_rows",
        lambda include_hidden=False, *, record_activity=True: (
            [{"code": "KovaaKsTestCode", "hidden": True}] if include_hidden else []
        ),
    )

    rows, status, *_, grid_options = playlists.load_playlist_overview_rows(
        True, False, None, 0, 0
    )

    assert rows == []
    assert status == ""
    assert _empty_table_reason(grid_options) == (
        "All playlists are hidden. Turn on the **Show hidden** switch to manage them."
    )


def _assert_percentiles_unavailable_status(status):
    """Pin the unset-username status line, copy and link alike."""
    assert status[0] == "Percentiles unavailable. Set your KovaaK's username in "
    anchor = next(child for child in status if isinstance(child, dmc.Anchor))
    assert anchor.href == "/settings"
    assert anchor.children == "Settings"
    assert anchor.refresh is False
    assert status[2] == "."


def test_playlists_overview_without_a_username_explains_the_percentiles(monkeypatch):
    # Every percentile cell reads N/A while the username is unset, and nothing
    # else on the page says why. The absent-key case: the fixture store holds
    # no username key at all.
    _trigger(monkeypatch, "playlists-overview-mounted")
    monkeypatch.setattr(
        playlists,
        "build_playlist_overview_rows",
        lambda include_hidden=False, *, record_activity=True: [
            {"code": "KovaaKsTestCode"}
        ],
    )

    rows, status, *_, grid_options = playlists.load_playlist_overview_rows(
        True, False, None, 0, 0
    )

    assert rows == [{"code": "KovaaKsTestCode"}]
    _assert_percentiles_unavailable_status(status)
    assert grid_options is no_update


def test_playlists_overview_treats_an_empty_username_as_unset(monkeypatch):
    # A deliberate empty value is the same degraded state as an absent key
    # everywhere else in the app, so it reads the same here.
    _trigger(monkeypatch, "playlists-overview-mounted")
    settings_service.save_settings({"kovaaks_username": ""})
    monkeypatch.setattr(
        playlists,
        "build_playlist_overview_rows",
        lambda include_hidden=False, *, record_activity=True: [
            {"code": "KovaaKsTestCode"}
        ],
    )

    _rows, status, *_ = playlists.load_playlist_overview_rows(True, False, None, 0, 0)

    _assert_percentiles_unavailable_status(status)


def test_playlists_overview_name_column_uses_link_renderer():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}

    assert columns["name"]["cellRenderer"] == "PlaylistNameLink"


def test_playlists_overview_visibility_column_config():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}
    column = columns[playlists.VISIBILITY_COLUMN_ID]

    assert column["cellRenderer"] == "VisibilityAction"
    assert column["sortable"] is False


def test_playlists_overview_delete_column_config():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}
    column = columns[playlists.DELETE_COLUMN_ID]

    assert column["cellRenderer"] == "DeleteAction"
    assert column["sortable"] is False


def test_playlists_overview_delete_cell_click_does_not_navigate():
    assert (
        playlists.route_to_clicked_playlist(
            {"rowId": "UserCode", "colId": playlists.DELETE_COLUMN_ID}
        )
        is no_update
    )


def test_manage_delete_modal_opens_for_delete_cell(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-grid")
    monkeypatch.setattr(playlists, "get_user_root_playlist_codes", lambda: {"UserCode"})
    monkeypatch.setattr(
        playlists, "get_playlist_display_label", lambda _code: "My Playlist"
    )

    opened, target, message = playlists.manage_delete_modal(
        {"rowId": "UserCode", "colId": playlists.DELETE_COLUMN_ID}, 0
    )

    assert opened is True
    assert target == "UserCode"
    assert "My Playlist" in message
    assert "UserCode" in message


def test_manage_delete_modal_ignores_bundled_delete_cell(monkeypatch):
    # A bundled row renders no Delete link, but its empty delete cell still
    # emits cellClicked; the modal must not open for a non-user code (which
    # delete_user_playlist would refuse anyway, after a misleading dialog).
    _trigger(monkeypatch, "playlists-overview-grid")
    monkeypatch.setattr(playlists, "get_user_root_playlist_codes", lambda: {"UserCode"})
    monkeypatch.setattr(
        playlists,
        "get_playlist_display_label",
        lambda _code: pytest.fail("bundled delete cell must not reach the modal"),
    )

    result = playlists.manage_delete_modal(
        {"rowId": "BundledCode", "colId": playlists.DELETE_COLUMN_ID}, 0
    )

    assert result == (no_update, no_update, no_update)


def test_manage_delete_modal_ignores_non_delete_cells(monkeypatch):
    _trigger(monkeypatch, "playlists-overview-grid")

    result = playlists.manage_delete_modal({"rowId": "UserCode", "colId": "name"}, 0)

    assert result == (no_update, no_update, no_update)


def test_manage_delete_modal_cancel_closes(monkeypatch):
    _trigger(monkeypatch, "playlists-delete-cancel-button")

    opened, target, message = playlists.manage_delete_modal(None, 1)

    assert opened is False
    assert target is no_update
    assert message is no_update


def test_confirm_delete_playlist_success_rebuilds_and_forgets_visibility(monkeypatch):
    deleted = []
    hidden = []
    monkeypatch.setattr(
        playlists,
        "delete_user_playlist",
        lambda code: deleted.append(code) or None,
    )
    monkeypatch.setattr(playlists, "hide_playlist", hidden.append)
    # After the delete the code is gone from the playlist database, so the
    # label lookup must happen first — a late lookup fails the test.
    monkeypatch.setattr(
        playlists,
        "get_playlist_display_label",
        lambda code: (
            pytest.fail("label must be looked up before the delete")
            if deleted
            else "User Label"
        ),
    )

    notifications, hidden_ids, patch, rows_refresh, opened = (
        playlists.confirm_delete_playlist(1, "UserCode", 4, {})
    )

    assert deleted == ["UserCode"]
    # In a show-list, dropping membership IS forgetting the code, so
    # playlist_visibility.json does not accumulate dead codes.
    assert hidden == ["UserCode"]
    assert notifications[0]["color"] == "green"
    assert notifications[0]["message"] == 'Deleted "User Label" (UserCode).'
    assert notifications[0]["id"].startswith(
        f"{playlists.delete_successful_channel('UserCode')}-"
    )
    # Nothing to replace and no failure toast standing, so nothing is hidden.
    assert hidden_ids == []
    assert _registry_writes(patch) == {
        playlists.delete_successful_channel("UserCode"): notifications[0]["id"],
        playlists.DELETE_FAILED_CHANNEL: None,
    }
    assert rows_refresh == 5
    assert opened is False


def test_confirm_delete_playlist_failure_leaves_rows_and_visibility(monkeypatch):
    monkeypatch.setattr(playlists, "delete_user_playlist", lambda _code: "boom")
    monkeypatch.setattr(
        playlists,
        "hide_playlist",
        lambda _code: pytest.fail("a failed delete must not forget visibility"),
    )

    notifications, _hidden, patch, rows_refresh, opened = (
        playlists.confirm_delete_playlist(1, "UserCode", 4, {})
    )

    assert notifications[0]["color"] == "red"
    assert notifications[0]["message"] == "boom"
    # The failure lane rotates its own key and clears nothing else.
    assert _registry_writes(patch) == {
        playlists.DELETE_FAILED_CHANNEL: notifications[0]["id"]
    }
    assert rows_refresh is no_update
    assert opened is False


def test_confirm_delete_playlist_reports_the_delete_despite_a_failed_write(monkeypatch):
    """The file is already unlinked, so the delete's own outcome is the report.

    The dropped shown-set entry is bookkeeping with no observable consequence,
    so there is deliberately no split-outcome message here. What matters is
    that the request no longer fails: failing it would show nothing, and the
    natural retry renders a red "Playlist delete failed" toast for a delete
    that actually succeeded.
    """
    deleted = []
    monkeypatch.setattr(
        playlists,
        "delete_user_playlist",
        lambda code: deleted.append(code) or None,
    )
    monkeypatch.setattr(
        playlists, "get_playlist_display_label", lambda _code: "User Label"
    )

    def refuse_to_write(_code):
        raise PermissionError("locked by another process")

    monkeypatch.setattr(playlists, "hide_playlist", refuse_to_write)

    notifications, _hidden, _patch, rows_refresh, opened = (
        playlists.confirm_delete_playlist(1, "UserCode", 4, {})
    )

    assert deleted == ["UserCode"]
    assert notifications[0]["color"] == "green"
    assert notifications[0]["title"] == "Playlist deleted"
    assert notifications[0]["message"] == 'Deleted "User Label" (UserCode).'
    assert rows_refresh == 5
    assert opened is False


def test_playlists_overview_visibility_toggle_propagates_a_failed_write(monkeypatch):
    """The toggle prints no claim, so it may keep propagating (PR #183 rule).

    Nothing was committed and nothing false is displayed: the row is simply
    never rebuilt, and the next click retries. Pinned so a future catch-all
    "fix" cannot quietly turn this into a notification.
    """
    _trigger(monkeypatch, "playlists-overview-grid")

    def refuse_to_write(_code):
        raise PermissionError("locked by another process")

    monkeypatch.setattr(playlists, "toggle_playlist_visibility", refuse_to_write)

    with pytest.raises(PermissionError):
        playlists.update_playlist_visibility(
            {"rowId": "UserCode", "colId": playlists.VISIBILITY_COLUMN_ID}, 4, {}
        )


def test_confirm_delete_playlist_without_target_noops(monkeypatch):
    monkeypatch.setattr(
        playlists,
        "delete_user_playlist",
        lambda _code: pytest.fail("no target must not trigger a delete"),
    )

    result = playlists.confirm_delete_playlist(1, None, 0, {})

    assert result == (no_update, no_update, no_update, no_update, no_update)


def test_render_superseded_alert_hidden_when_no_files(monkeypatch):
    monkeypatch.setattr(playlists, "get_superseded_user_playlist_files", lambda: [])

    class_name, text = playlists.render_superseded_alert(True, 0)

    assert class_name == playlists.SUPERSEDED_NOTICE_HIDDEN_CLASS
    assert text == ""


def test_render_superseded_alert_shows_count_when_files_exist(monkeypatch):
    monkeypatch.setattr(
        playlists,
        "get_superseded_user_playlist_files",
        lambda: [(Path("a.json"), "C1"), (Path("b.json"), "C2")],
    )

    class_name, text = playlists.render_superseded_alert(True, 1)

    assert class_name == playlists.SUPERSEDED_NOTICE_CLASS
    assert "2 leftover playlist files" in text


def test_manage_superseded_modal_opens_with_count(monkeypatch):
    _trigger(monkeypatch, "playlists-superseded-delete-button")
    monkeypatch.setattr(
        playlists,
        "get_superseded_user_playlist_files",
        lambda: [(Path("a.json"), "C1")],
    )

    opened, message = playlists.manage_superseded_modal(1, 0)

    assert opened is True
    assert "1 leftover playlist file" in message


def test_manage_superseded_modal_cancel_closes(monkeypatch):
    _trigger(monkeypatch, "playlists-superseded-cancel-button")

    opened, message = playlists.manage_superseded_modal(0, 1)

    assert opened is False
    assert message is no_update


def test_confirm_delete_superseded_success_refreshes(monkeypatch):
    monkeypatch.setattr(
        playlists, "delete_superseded_user_playlist_files", lambda: None
    )

    notifications, hidden, patch, rows_refresh, opened = (
        playlists.confirm_delete_superseded(1, 2, {})
    )

    assert notifications[0]["color"] == "green"
    assert hidden == []
    # The success clears the cleanup failure lane it answers.
    assert _registry_writes(patch) == {
        playlists.CLEANUP_SUCCESSFUL_CHANNEL: notifications[0]["id"],
        playlists.CLEANUP_FAILED_CHANNEL: None,
    }
    assert rows_refresh == 3
    assert opened is False


def test_confirm_delete_superseded_failure_still_refreshes(monkeypatch):
    # A partial failure still prunes the files it removed, so the alert must
    # re-render with the reduced count even on error.
    monkeypatch.setattr(
        playlists, "delete_superseded_user_playlist_files", lambda: "nope"
    )

    notifications, _hidden, patch, rows_refresh, opened = (
        playlists.confirm_delete_superseded(1, 2, {})
    )

    assert notifications[0]["color"] == "red"
    assert notifications[0]["message"] == "nope"
    assert _registry_writes(patch) == {
        playlists.CLEANUP_FAILED_CHANNEL: notifications[0]["id"]
    }
    assert rows_refresh == 3
    assert opened is False


def test_confirm_delete_superseded_ignores_initial_load(monkeypatch):
    # Regression: under DashProxy an allow_duplicate callback can fire once on
    # initial page load with n_clicks=None; a destructive handler must never
    # delete without a real confirm click.
    monkeypatch.setattr(
        playlists,
        "delete_superseded_user_playlist_files",
        lambda: pytest.fail("must not delete files without a confirm click"),
    )

    assert playlists.confirm_delete_superseded(None, 0, {}) == (
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
    )


def test_confirm_delete_playlist_ignores_initial_load(monkeypatch):
    monkeypatch.setattr(
        playlists,
        "delete_user_playlist",
        lambda _code: pytest.fail("must not delete without a confirm click"),
    )

    assert playlists.confirm_delete_playlist(None, "UserCode", 0, {}) == (
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
    )


def test_manage_superseded_modal_ignores_initial_load(monkeypatch):
    _trigger(monkeypatch, None)
    monkeypatch.setattr(
        playlists,
        "get_superseded_user_playlist_files",
        lambda: pytest.fail("initial load must not open the cleanup modal"),
    )

    assert playlists.manage_superseded_modal(None, None) == (no_update, no_update)


def _walk_components(component):
    yield component
    children = getattr(component, "children", None)
    if children is None:
        return
    if isinstance(children, (list, tuple)):
        for child in children:
            yield from _walk_components(child)
        return
    yield from _walk_components(children)


def test_playlists_overview_layout_includes_page_title():
    page = playlists.layout()
    titles = [
        component
        for component in _walk_components(page)
        if isinstance(component, dmc.Title)
    ]

    assert len(titles) == 1
    assert titles[0].children == "Playlists"
    assert titles[0].order == 2


def test_playlists_overview_layout_includes_show_hidden_switch_and_row_muting():
    page = playlists.layout()
    grid = page.children[-1]
    switch = next(
        component
        for component in _walk_components(page)
        if getattr(component, "id", None) == "playlists-overview-show-hidden"
    )

    assert switch.checked is False
    # The toggle is remembered across visits (localStorage) so the management
    # view stays how the user left it.
    assert switch.persistence is True
    assert grid.rowClassRules == {
        "playlist-overview-row-hidden": "params.data.hidden",
    }


def test_the_leftover_files_notice_is_a_paper_not_an_alert():
    """A focusable button must not sit inside Mantine's ``role="alert"`` root.

    The callbacks and the cleanup flow are covered above, but never the
    component type, so an implementation that only repainted the alert would
    pass every other test here while keeping the role mismatch.
    """
    page = playlists.layout()
    notice = next(
        component
        for component in _walk_components(page)
        if getattr(component, "id", None) == "playlists-superseded-alert"
    )
    button_ids = {
        getattr(child, "id", None)
        for child in _walk_components(notice)
        if isinstance(child, dmc.Button)
    }

    assert isinstance(notice, dmc.Paper)
    assert not isinstance(notice, dmc.Alert)
    assert "playlists-superseded-delete-button" in button_ids


def test_playlists_overview_layout_includes_quick_filter_input():
    page = playlists.layout()
    quick_filter = next(
        component
        for component in _walk_components(page)
        if getattr(component, "id", None) == "playlists-overview-quick-filter"
    )
    sink_ids = {getattr(child, "id", None) for child in page.children}

    assert quick_filter.placeholder == "Filter playlists"
    # The client-side callback needs a sink store to output into.
    assert "playlists-overview-quick-filter-sink" in sink_ids


def test_import_modal_help_names_the_import_button_in_bold():
    # The Columns menu's checkboxes carry dict IDs, which cannot key a dict.
    components = {
        component.id: component
        for component in _walk_components(playlists.layout())
        if isinstance(getattr(component, "id", None), str)
    }
    field = components["playlists-import-textinput"]

    assert components["playlists-import-modal"].title == "Import playlist"
    assert field.placeholder == "KovaaK's playlist code"
    assert rendered_text(field.description) == (
        "Paste a KovaaK's playlist share code and press **Import** to add that "
        "playlist to this list."
    )


def test_import_playlist_shows_the_canonical_stored_code(monkeypatch):
    _trigger(monkeypatch, "playlists-import-button")
    # KovaaK's canonicalizes pasted codes; the stored code is what visibility
    # must persist, or a non-canonical paste imports hidden once a
    # visibility file exists.
    monkeypatch.setattr(
        playlists,
        "load_playlist_from_code",
        lambda _code: (None, "CanonicalCode"),
    )
    shown = []
    enqueued = []
    monkeypatch.setattr(playlists, "show_playlist", shown.append)
    monkeypatch.setattr(
        playlists,
        "enqueue_playlist_percentile_warmup",
        enqueued.append,
    )

    notifications, hidden, patch, import_refresh, opened, value, error = (
        playlists.import_playlist(1, "  canonicalcode  ", 0, {})
    )

    assert shown == ["CanonicalCode"]
    assert hidden == []
    # Keyed by the canonical stored code, and clearing the failure lane the
    # success answers.
    assert _registry_writes(patch) == {
        playlists.import_successful_channel("CanonicalCode"): notifications[0]["id"],
        playlists.IMPORT_FAILED_CHANNEL: None,
    }
    assert enqueued == ["CanonicalCode"]
    assert notifications[0]["color"] == "green"
    # The toast names the playlist by its canonical stored code, not the pasted
    # input. "CanonicalCode" is not in the database, so its display label is the
    # code itself.
    assert notifications[0]["title"] == "Playlist imported"
    assert notifications[0]["message"] == 'Imported "CanonicalCode" (CanonicalCode).'
    # A successful import bumps the refresh store so the grid rebuilds, then
    # closes the modal and clears the field so the user sees the new row.
    assert import_refresh == 1
    assert opened is False
    assert value == ""
    # Any non-empty submit clears the inline validation error.
    assert error is None


def test_import_playlist_ignores_phantom_initial_fire(monkeypatch):
    _trigger(monkeypatch, None)
    monkeypatch.setattr(
        playlists,
        "load_playlist_from_code",
        lambda _code: pytest.fail("phantom initial fire must not import"),
    )

    result = playlists.import_playlist(None, "KovaaKsTestCode", 2, {})

    assert result == (
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
    )


def test_import_playlist_failure_does_not_show(monkeypatch):
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(
        playlists, "load_playlist_from_code", lambda _code: ("boom", None)
    )
    monkeypatch.setattr(
        playlists,
        "show_playlist",
        lambda _code: pytest.fail("must not mark failed imports as shown"),
    )

    notifications, hidden, patch, import_refresh, opened, value, error = (
        playlists.import_playlist(1, "BadCode", 3, {})
    )

    assert notifications[0]["color"] == "red"
    assert notifications[0]["message"] == "boom"
    assert hidden == []
    assert _registry_writes(patch) == {
        playlists.IMPORT_FAILED_CHANNEL: notifications[0]["id"]
    }
    # A failed import must not rebuild rows, and leaves the modal open with the
    # pasted code intact so the user can correct it.
    assert import_refresh is no_update
    assert opened is no_update
    assert value is no_update
    # A non-empty (if refused) submit still clears the inline validation error.
    assert error is None


def test_import_playlist_duplicate_of_hidden_appends_unhide_hint(monkeypatch):
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(
        playlists,
        "load_playlist_from_code",
        lambda _code: (
            'The playlist code ExistingCode is already imported as "Same Name".',
            "ExistingCode",
        ),
    )
    monkeypatch.setattr(playlists, "is_playlist_shown", lambda _code: False)
    monkeypatch.setattr(
        playlists,
        "show_playlist",
        lambda _code: pytest.fail("a refused import must not be shown"),
    )

    notifications, _hidden, _patch, import_refresh, opened, value, error = (
        playlists.import_playlist(1, "ExistingCode", 0, {})
    )

    assert notifications[0]["color"] == "red"
    assert rendered_text(notifications[0]["message"]) == (
        'The playlist code ExistingCode is already imported as "Same Name". It is '
        "currently hidden. Turn on the **Show hidden** switch on this page, then "
        "click the eye icon on its row to show it."
    )
    assert import_refresh is no_update
    assert opened is no_update
    assert value is no_update
    assert error is None


def test_import_playlist_duplicate_of_visible_omits_hint(monkeypatch):
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(
        playlists,
        "load_playlist_from_code",
        lambda _code: (
            'The playlist code ExistingCode is already imported as "Same Name".',
            "ExistingCode",
        ),
    )
    monkeypatch.setattr(playlists, "is_playlist_shown", lambda _code: True)

    notifications, *_rest = playlists.import_playlist(1, "ExistingCode", 0, {})

    assert notifications[0]["message"] == (
        'The playlist code ExistingCode is already imported as "Same Name".'
    )


@pytest.mark.parametrize("submitted", ["", "   "])
def test_import_playlist_empty_code_sets_inline_error(monkeypatch, submitted):
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(
        playlists,
        "load_playlist_from_code",
        lambda _code: pytest.fail("empty submit must not hit the import service"),
    )

    notifications, hidden, patch, import_refresh, opened, value, error = (
        playlists.import_playlist(1, submitted, 0, {})
    )

    # A local validation problem: an inline field error, no notification, and
    # nothing else touched.
    assert error == "Enter a playlist code."
    assert notifications is no_update
    assert (hidden, patch) == (no_update, no_update)
    assert import_refresh is no_update
    assert opened is no_update
    assert value is no_update


def test_import_playlist_success_message_uses_display_label(monkeypatch):
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(
        playlists,
        "load_playlist_from_code",
        lambda _code: (None, "CanonicalCode"),
    )
    # The disambiguated display label can differ from the raw code; the toast
    # must use it, paired with the canonical code.
    monkeypatch.setattr(
        playlists, "get_playlist_display_label", lambda _code: "My Playlist"
    )
    monkeypatch.setattr(playlists, "show_playlist", lambda _code: None)
    monkeypatch.setattr(
        playlists, "enqueue_playlist_percentile_warmup", lambda _code: None
    )

    notifications, *_ = playlists.import_playlist(1, "canonicalcode", 0, {})

    assert notifications[0]["title"] == "Playlist imported"
    assert notifications[0]["message"] == 'Imported "My Playlist" (CanonicalCode).'


def test_import_playlist_reports_a_failed_visibility_write(monkeypatch):
    """The playlist file is already written, so the import must still report.

    An antivirus lock exhausts the atomic replace's retries and re-raises.
    Letting that escape would fail the Dash request: no output applied, so the
    user gets no confirmation at all for a playlist that did land on disk.
    """
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(
        playlists,
        "load_playlist_from_code",
        lambda _code: (None, "CanonicalCode"),
    )
    monkeypatch.setattr(
        playlists, "get_playlist_display_label", lambda _code: "My Playlist"
    )

    def refuse_to_write(_code):
        raise PermissionError("locked by another process")

    enqueued = []
    monkeypatch.setattr(playlists, "show_playlist", refuse_to_write)
    monkeypatch.setattr(
        playlists,
        "enqueue_playlist_percentile_warmup",
        enqueued.append,
    )

    notifications, _hidden, patch, import_refresh, opened, value, error = (
        playlists.import_playlist(1, "canonicalcode", 0, {})
    )

    notification = notifications[0]
    assert notification["color"] == "orange"
    assert notification["id"].startswith(
        f"{playlists.import_visibility_failed_channel('CanonicalCode')}-"
    )
    # The split outcome is still a landing, so it clears the failure lane too.
    assert _registry_writes(patch) == {
        playlists.import_visibility_failed_channel("CanonicalCode"): notification["id"],
        playlists.IMPORT_FAILED_CHANNEL: None,
    }
    # Never generic "import failed" wording: the import succeeded, and the
    # message names what landed plus the eye-toggle recovery.
    assert notification["title"] == "Playlist imported but hidden"
    assert rendered_text(notification["message"]) == (
        'Imported "My Playlist" (CanonicalCode). '
        "It couldn't be marked visible, so it may be missing from playlist "
        "selectors. Turn on the **Show hidden** switch on this page, then click "
        "the eye icon on its row to show it."
    )
    # Every other output matches the success path.
    assert import_refresh == 1
    assert opened is False
    assert value == ""
    assert error is None
    # The playlist file exists, so the warmup enqueue must not be skipped.
    assert enqueued == ["CanonicalCode"]


def test_back_to_back_imports_of_two_playlists_both_answer(monkeypatch):
    """The reported bug, in the shape it was reported.

    Importing playlist B while playlist A's green toast is still up used to
    show nothing, because both emissions carried one stable id and ``show``
    ignores a duplicate. Subject-keyed channels give them different keys, so
    neither hides the other and both toasts stand.
    """
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(playlists, "load_playlist_from_code", lambda code: (None, code))
    monkeypatch.setattr(playlists, "get_playlist_display_label", lambda code: code)
    monkeypatch.setattr(playlists, "show_playlist", lambda _code: None)
    monkeypatch.setattr(
        playlists, "enqueue_playlist_percentile_warmup", lambda _code: None
    )
    registry: dict[str, str | None] = {}

    first, first_hidden, first_patch, *_rest = playlists.import_playlist(
        1, "PlaylistA", 0, registry
    )
    registry.update(_registry_writes(first_patch))
    second, second_hidden, second_patch, *_rest = playlists.import_playlist(
        2, "PlaylistB", 1, registry
    )
    registry.update(_registry_writes(second_patch))

    assert first[0]["id"] != second[0]["id"]
    assert first_hidden == second_hidden == []
    assert registry[playlists.import_successful_channel("PlaylistA")] == first[0]["id"]
    assert registry[playlists.import_successful_channel("PlaylistB")] == second[0]["id"]


def test_re_importing_one_playlist_replaces_its_own_toast(monkeypatch):
    """The other half of the rule: one subject replaces itself.

    Delete-then-re-import is a supported cycle, so the same playlist can report
    two byte-identical import successes inside one toast lifetime. The second
    emission re-pops under the same channel key and retires the first instance.
    """
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(playlists, "load_playlist_from_code", lambda code: (None, code))
    monkeypatch.setattr(playlists, "get_playlist_display_label", lambda code: code)
    monkeypatch.setattr(playlists, "show_playlist", lambda _code: None)
    monkeypatch.setattr(playlists, "hide_playlist", lambda _code: None)
    monkeypatch.setattr(playlists, "delete_user_playlist", lambda _code: None)
    monkeypatch.setattr(
        playlists, "enqueue_playlist_percentile_warmup", lambda _code: None
    )
    registry: dict[str, str | None] = {}

    imported, _hidden, patch, *_rest = playlists.import_playlist(
        1, "PlaylistA", 0, registry
    )
    registry.update(_registry_writes(patch))
    deleted, deleted_hidden, patch, *_rest = playlists.confirm_delete_playlist(
        1, "PlaylistA", 1, registry
    )
    registry.update(_registry_writes(patch))
    reimported, reimport_hidden, patch, *_rest = playlists.import_playlist(
        2, "PlaylistA", 2, registry
    )
    registry.update(_registry_writes(patch))

    # The delete is a different fact under its own key, so it stacks.
    assert deleted_hidden == []
    assert deleted[0]["id"] != imported[0]["id"]
    # The re-import is the same fact about the same subject, so it replaces.
    assert reimport_hidden == [imported[0]["id"]]
    assert reimported[0]["id"] != imported[0]["id"]
    assert (
        registry[playlists.import_successful_channel("PlaylistA")]
        == reimported[0]["id"]
    )


def test_a_corrected_import_clears_the_refusal_it_answers(monkeypatch):
    """A failure channel claims to report the latest attempt."""
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(playlists, "get_playlist_display_label", lambda code: code)
    monkeypatch.setattr(playlists, "show_playlist", lambda _code: None)
    monkeypatch.setattr(
        playlists, "enqueue_playlist_percentile_warmup", lambda _code: None
    )
    monkeypatch.setattr(
        playlists, "load_playlist_from_code", lambda _code: ("boom", None)
    )
    registry: dict[str, str | None] = {}

    refused, _hidden, patch, *_rest = playlists.import_playlist(
        1, "BadCode", 0, registry
    )
    registry.update(_registry_writes(patch))

    monkeypatch.setattr(playlists, "load_playlist_from_code", lambda code: (None, code))
    _imported, hidden, patch, *_rest = playlists.import_playlist(
        2, "GoodCode", 1, registry
    )
    registry.update(_registry_writes(patch))

    assert hidden == [refused[0]["id"]]
    assert registry[playlists.IMPORT_FAILED_CHANNEL] is None


def test_import_playlist_refresh_bump_rebuilds_rows(monkeypatch):
    _trigger(monkeypatch, "playlists-rows-refresh")
    settings_service.save_settings({"kovaaks_username": "MingoDynasty"})
    monkeypatch.setattr(
        playlists,
        "build_playlist_overview_rows",
        lambda include_hidden=False, *, record_activity=True: [
            {"code": "KovaaKsTestCode"}
        ],
    )

    rows, status, *_ = playlists.load_playlist_overview_rows(True, False, None, 1, 0)

    assert rows == [{"code": "KovaaKsTestCode"}]
    assert status == ""


def test_playlists_overview_sortable_columns_use_nulls_last_comparator():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}

    for field in [
        "played_sort",
        "runs_sort",
        "last_played_sort",
        "median_percentile_sort",
        "lowest_percentile_sort",
    ]:
        assert columns[field]["comparator"] == {"function": "nullsLastComparator"}


def test_playlists_overview_type_column_uses_badge_renderer():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}

    assert columns["type_display"]["cellRenderer"] == "TypeBadge"
    # Regression: a 110px floor ellipsized the BENCHMARK pill when autoSize
    # ran against a not-yet-loaded grid.
    assert columns["type_display"]["minWidth"] == 140


def test_playlists_overview_defaults_to_staleness_sort():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}

    assert columns["last_played_sort"]["sort"] == "desc"
    assert all(
        "sort" not in column
        for column in playlists.TABLE_COLUMN_DEFS
        if column["field"] != "last_played_sort"
    )


def test_playlists_overview_last_played_follows_relative_time_conventions():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}
    column = columns["last_played_sort"]

    assert column["valueFormatter"] == {
        "function": "relativeTime(params.value, 'Never')"
    }
    assert column["tooltipValueGetter"] == {"function": playlists.LAST_PLAYED_TOOLTIP}
    assert "stalest_scenario" in playlists.LAST_PLAYED_TOOLTIP
    assert "relativeTime(params.data.stalest_sort" in playlists.LAST_PLAYED_TOOLTIP


def test_playlists_overview_header_tooltips_cover_exactly_the_cryptic_columns():
    # Pin the exact set so adding a column forces a conscious tooltip decision.
    fields_with_header_tooltip = {
        column["field"]
        for column in playlists.TABLE_COLUMN_DEFS
        if "headerTooltip" in column
    }

    assert fields_with_header_tooltip == {
        "type_display",
        "benchmark_id",
        "played_sort",
        "median_percentile_sort",
        "lowest_percentile_sort",
    }


def test_playlists_overview_percentile_header_tooltips_explain_resolution_gate():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}

    for field in ["median_percentile_sort", "lowest_percentile_sort"]:
        assert "once every played scenario" in columns[field]["headerTooltip"]


def test_playlists_overview_percentile_placeholders_are_dimmed_and_explained():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}

    for field in ["median_percentile_sort", "lowest_percentile_sort"]:
        column = columns[field]
        cell_class = column["cellClass"]["function"]
        assert "percentile_aggregates_resolved" in cell_class
        assert "playlist-overview-percentile-placeholder" in cell_class
        tooltip = column["tooltipValueGetter"]["function"]
        assert "played_count" in tooltip
        assert "have data. Open the playlist to fetch it now." in tooltip

    assert columns["median_percentile_sort"]["cellClass"] == {
        "function": playlists.PERCENTILE_CELL_CLASS
    }
    assert columns["lowest_percentile_sort"]["cellClass"] == {
        "function": playlists.LOWEST_PERCENTILE_CELL_CLASS
    }

    assert columns["median_percentile_sort"]["tooltipValueGetter"] == {
        "function": playlists.PERCENTILE_TOOLTIP
    }
    assert columns["lowest_percentile_sort"]["tooltipValueGetter"] == {
        "function": playlists.LOWEST_PERCENTILE_TOOLTIP
    }


def test_playlists_overview_lowest_percentile_values_signal_their_tooltip():
    # The "Lowest: <scenario>" detail is hover-only, so a resolved value must
    # carry the dotted-underline affordance — otherwise nobody knows to hover.
    assert playlists.LOWEST_PERCENTILE_CELL_CLASS == (
        "params.data.percentile_aggregates_resolved"
        " ? (params.value == null ? null : 'cell-tooltip-affordance')"
        " : 'playlist-overview-percentile-placeholder'"
    )


def test_playlists_overview_visibility_column_has_tooltip():
    columns = {column["field"]: column for column in playlists.TABLE_COLUMN_DEFS}

    assert columns[playlists.VISIBILITY_COLUMN_ID]["tooltipValueGetter"] == {
        "function": playlists.VISIBILITY_TOOLTIP
    }


def test_playlists_overview_grid_rows_navigate_by_playlist_code():
    page = playlists.layout()
    grid = page.children[-1]

    assert grid.dashGridOptions["getRowId"] == {"function": "params.data.code"}
    assert grid.dashGridOptions["tooltipShowDelay"] == 0
    assert grid.dangerously_allow_code is True


def test_playlists_overview_grid_uses_bounded_viewport_layout():
    page = playlists.layout()
    grid = page.children[-1]

    assert page.className == "page-fill-column"
    assert grid.style == {
        "flex": 1,
        "height": "100%",
        "width": "100%",
        "minHeight": 300,
    }
    assert not any(isinstance(component, dcc.Loading) for component in page.children)
    assert grid.columnSize == "autoSize"
    assert grid.columnSizeOptions == playlists.COLUMN_SIZE_OPTIONS


def test_playlists_overview_grid_has_no_initial_row_data():
    grid = playlists.layout().children[-1]

    assert "rowData" not in grid.to_plotly_json()["props"]


def test_playlists_overview_layout_includes_relative_time_refresh_interval():
    page = playlists.layout()
    children_by_id = {getattr(child, "id", None): child for child in page.children}

    interval = children_by_id["playlists-overview-relative-time-interval"]

    assert "playlists-overview-relative-time-refresh" in children_by_id
    assert interval.interval == 30_000
    assert interval.n_intervals == 0


def test_playlists_overview_layout_includes_enable_only_warmup_interval():
    page = playlists.layout()
    children_by_id = {getattr(child, "id", None): child for child in page.children}

    interval = children_by_id["playlists-overview-warmup-interval"]

    assert "playlists-overview-warmup-generation" in children_by_id
    assert interval.interval == playlists.WARMUP_REFRESH_INTERVAL_MS
    assert interval.n_intervals == 0
    assert interval.disabled is True


def test_playlist_scenarios_cell_click_callback_builds_run_history_link():
    assert (
        playlist_scenarios.route_to_scenario_run_history(
            {"colId": "scenario", "value": "VT Pasu & Friends"},
            "Code/One",
        )
        == "/run-history?playlist_code=Code%2FOne&scenario=VT+Pasu+%26+Friends"
    )


def test_aim_training_journey_page_inherits_shell_theme_provider():
    page = aim_training_journey.layout()

    assert isinstance(page, dmc.Box)
    assert all(not isinstance(child, dmc.MantineProvider) for child in page.children)


def test_aim_training_journey_playlist_picker_shares_home_scroll_and_height():
    picker = next(
        component
        for component in _walk_components(aim_training_journey.layout())
        if getattr(component, "id", None) == "playlists-multi-select"
    )

    # Adopted from the Run History filter via the shared preset so the two
    # dropdowns scroll and cap height consistently once the library grows past
    # a screen.
    assert picker.scrollAreaProps == {"type": "always"}
    assert picker.maxDropdownHeight == "75vh"
    # The picker is its row's flex item, so it takes the shared sizing itself.
    assert {
        prop: getattr(picker, prop) for prop in PLAYLIST_SELECTOR_SIZING
    } == PLAYLIST_SELECTOR_SIZING


def test_aim_training_journey_layout_uses_graph_placeholder():
    graph = next(
        component
        for component in _walk_components(aim_training_journey.layout())
        if getattr(component, "id", None) == "aim-training-journey-graph"
    )

    assert not graph.figure.layout.annotations
    assert graph.figure.layout.paper_bgcolor == "rgba(0,0,0,0)"
    assert graph.figure.layout.plot_bgcolor == "rgba(0,0,0,0)"
    assert graph.figure.layout.xaxis.visible is False
    assert graph.figure.layout.yaxis.visible is False
    assert graph.figure.layout.dragmode is False


def test_aim_training_journey_no_selection_returns_themed_empty_state(monkeypatch):
    dmc.add_figure_templates()
    monkeypatch.setattr(
        aim_training_journey,
        "filter_known_playlist_codes",
        lambda _selected_playlists: [],
    )

    for selected_playlists in (None, ["Unknown playlist"]):
        figure = aim_training_journey.generate_graph(
            selected_playlists,
            10,
            "dark",
        )

        assert figure.layout.annotations[0].text == "<b>No playlists selected</b>"
        assert figure.layout.annotations[1].text == (
            "Choose one or more playlists to compare progress."
        )
        assert figure.layout.template.layout.paper_bgcolor == "#242424"


def test_aim_training_journey_missing_checkpoint_returns_themed_empty_state(
    monkeypatch,
):
    dmc.add_figure_templates()
    monkeypatch.setattr(
        aim_training_journey,
        "filter_known_playlist_codes",
        lambda selected_playlists: selected_playlists,
    )

    figure = aim_training_journey.generate_graph(["Playlist"], None, "light")

    assert figure.layout.annotations[0].text == "<b>Graph settings incomplete</b>"
    assert figure.layout.annotations[1].text == (
        "Set a checkpoint hour to plot progress."
    )
    assert figure.layout.template.layout.paper_bgcolor == "#ffffff"


def test_aim_training_journey_graph_applies_selected_theme(monkeypatch):
    dmc.add_figure_templates()

    monkeypatch.setattr(
        aim_training_journey,
        "filter_known_playlist_codes",
        lambda selected_playlists: selected_playlists,
    )
    monkeypatch.setattr(
        aim_training_journey,
        "get_playlist_display_label",
        lambda playlist_code: playlist_code,
    )
    monkeypatch.setattr(
        aim_training_journey,
        "get_aim_training_journey_for_playlists",
        lambda selected_playlists: {
            selected_playlists[0]: {datetime(2025, 1, 1): 0.5},
        },
    )
    monkeypatch.setattr(
        aim_training_journey,
        "get_aim_training_checkpoints",
        lambda checkpoint_hour: {},
    )

    light_figure = aim_training_journey.generate_graph(["Playlist"], 10, "light")
    dark_figure = aim_training_journey.generate_graph(["Playlist"], 10, "dark")

    assert light_figure.layout.template.layout.paper_bgcolor == "#ffffff"
    assert dark_figure.layout.template.layout.paper_bgcolor == "#242424"


def test_aim_training_journey_filters_stale_values_and_disambiguates_labels(
    monkeypatch,
):
    dmc.add_figure_templates()
    seen_codes = []

    monkeypatch.setattr(
        aim_training_journey,
        "filter_known_playlist_codes",
        lambda selected_playlists: [
            playlist_code
            for playlist_code in selected_playlists
            if playlist_code in {"CodeA", "CodeB"}
        ],
    )

    def fake_journey(selected_playlists):
        seen_codes.append(selected_playlists)
        return {
            "CodeA": {datetime(2025, 1, 1): 0.5},
            "CodeB": {datetime(2025, 1, 1): 0.75},
        }

    monkeypatch.setattr(
        aim_training_journey,
        "get_aim_training_journey_for_playlists",
        fake_journey,
    )
    monkeypatch.setattr(
        aim_training_journey,
        "get_aim_training_checkpoints",
        lambda checkpoint_hour: {},
    )
    monkeypatch.setattr(
        aim_training_journey,
        "get_playlist_display_label",
        lambda playlist_code: {
            "CodeA": "Same Name (CodeA)",
            "CodeB": "Same Name (CodeB)",
        }[playlist_code],
    )

    figure = aim_training_journey.generate_graph(
        ["Old Playlist Name", "CodeA", "CodeB"],
        10,
        "light",
    )

    assert seen_codes == [["CodeA", "CodeB"]]
    assert [trace.name for trace in figure.data] == [
        "Same Name (CodeA)",
        "Same Name (CodeB)",
    ]


def test_aim_training_journey_waits_for_color_scheme():
    with pytest.raises(PreventUpdate):
        aim_training_journey.generate_graph(["Playlist"], 10, None)


def test_playlist_scenarios_page_loads_rows_for_imported_playlist(monkeypatch):
    playlist = PlaylistData(
        name="Voltaic Benchmarks",
        code="KovaaKsTestCode",
        scenarios=[Scenario(name="First")],
    )
    expected_rows = [
        {
            "scenario": "First",
            "playlist_order": 0,
            "status": "RANKED",
            "position_display": "10",
            "position_sort": 10,
            "total_display": "100",
            "total_sort": 100,
            "percentile_display": "90.50%",
            "percentile_sort": 90.5,
            "href": playlist_scenarios.scenario_run_history_href(
                "First", "KovaaKsTestCode"
            ),
        }
    ]
    monkeypatch.setattr(data_service, "playlist_database", {playlist.code: playlist})
    settings_service.save_settings({"kovaaks_username": "MingoDynasty"})

    snapshots = []

    def fake_build_rows(playlist_code, generation_token, *, typical):
        assert playlist_code == "KovaaKsTestCode"
        assert generation_token == "generation-1"
        snapshots.append(typical)
        return expected_rows

    def fake_start_fill(playlist_code, generation_token, *, typical):
        snapshots.append(typical)
        return playlist_code == "KovaaKsTestCode" and generation_token == "generation-1"

    monkeypatch.setattr(
        playlist_scenarios,
        "build_playlist_scenario_rank_rows",
        fake_build_rows,
    )
    monkeypatch.setattr(
        playlist_scenarios,
        "uuid4",
        lambda: SimpleNamespace(hex="generation-1"),
    )
    monkeypatch.setattr(
        playlist_scenarios, "start_playlist_scenario_fill", fake_start_fill
    )

    rows, status, generation, disabled, grid_options = (
        playlist_scenarios.load_playlist_scenario_rows("KovaaKsTestCode")
    )

    assert rows == expected_rows
    # Each row gains an anchor href for the ScenarioLink renderer.
    assert rows[0]["href"] == playlist_scenarios.scenario_run_history_href(
        "First", "KovaaKsTestCode"
    )
    assert status == "Updating positions from KovaaK's… 0/1"
    assert generation == "generation-1"
    assert disabled is False
    assert grid_options is no_update
    # One snapshot per table build: the fill's rows must show the typical
    # values phase 1 showed.
    first, second = snapshots
    assert first is second
    assert playlist_scenarios.layout("KovaaKsTestCode") is not None


def test_playlist_scenarios_row_href_encodes_scenario_with_space(monkeypatch):
    playlist = PlaylistData(
        name="Voltaic Benchmarks",
        code="KovaaKsTestCode",
        scenarios=[Scenario(name="VT Pasu Air")],
    )
    monkeypatch.setattr(data_service, "playlist_database", {playlist.code: playlist})
    settings_service.save_settings({"kovaaks_username": "MingoDynasty"})
    monkeypatch.setattr(
        playlist_scenarios,
        "build_playlist_scenario_rank_rows",
        lambda _code, _token, *, typical: [
            {
                "scenario": "VT Pasu Air",
                "href": playlist_scenarios.scenario_run_history_href(
                    "VT Pasu Air", "KovaaKsTestCode"
                ),
            }
        ],
    )
    monkeypatch.setattr(
        playlist_scenarios,
        "start_playlist_scenario_fill",
        lambda *_args, **_kwargs: True,
    )

    rows, *_ = playlist_scenarios.load_playlist_scenario_rows("KovaaKsTestCode")

    assert rows[0]["href"] == (
        "/run-history?playlist_code=KovaaKsTestCode&scenario=VT+Pasu+Air"
    )


def test_playlist_scenarios_layout_includes_quick_filter_input():
    page = playlist_scenarios.layout("KovaaKsTestCode")
    quick_filter = next(
        component
        for component in _walk_components(page)
        if getattr(component, "id", None) == "playlist-scenarios-quick-filter"
    )
    sink_ids = {getattr(child, "id", None) for child in page.children}

    assert quick_filter.placeholder == "Filter scenarios"
    # The client-side callback needs a sink store to output into.
    assert "playlist-scenarios-quick-filter-sink" in sink_ids


def _text_content(component):
    return "".join(
        str(child.children)
        for child in _walk_components(component)
        if isinstance(child, (dmc.Title, dmc.Text)) and isinstance(child.children, str)
    )


def test_playlist_scenarios_header_shows_display_label_and_code(monkeypatch):
    monkeypatch.setattr(
        playlist_scenarios,
        "get_playlist_display_label",
        lambda code: f"Voltaic Benchmarks ({code})",
    )

    page = playlist_scenarios.layout("KovaaKsTestCode")
    header_text = _text_content(page)

    assert "Voltaic Benchmarks (KovaaKsTestCode)" in header_text
    assert "KovaaKsTestCode" in header_text


def test_playlist_scenarios_layout_without_code_renders_no_header(monkeypatch):
    monkeypatch.setattr(
        playlist_scenarios,
        "get_playlist_display_label",
        lambda _code: pytest.fail("no header must be rendered without a playlist code"),
    )

    page = playlist_scenarios.layout(None)
    titles = [
        component
        for component in _walk_components(page)
        if isinstance(component, dmc.Title)
    ]

    assert titles == []


def test_playlist_scenarios_page_title_carries_label_for_known_code(monkeypatch):
    monkeypatch.setattr(
        playlist_scenarios,
        "get_playlist_display_label",
        lambda code: f"Voltaic Benchmarks ({code})",
    )

    assert (
        playlist_scenarios._page_title("KovaaKsTestCode")
        == "Voltaic Benchmarks (KovaaKsTestCode) - Playlist Scenarios"
    )


def test_playlist_scenarios_page_title_falls_back_without_code(monkeypatch):
    monkeypatch.setattr(
        playlist_scenarios,
        "get_playlist_display_label",
        lambda _code: pytest.fail("falsy code must not reach the label lookup"),
    )

    assert playlist_scenarios._page_title() == "Playlist Scenarios"
    assert playlist_scenarios._page_title(None) == "Playlist Scenarios"


def test_playlist_scenarios_page_handles_unknown_playlist(monkeypatch):
    monkeypatch.setattr(data_service, "playlist_database", {})

    rows, status, generation, disabled, grid_options = (
        playlist_scenarios.load_playlist_scenario_rows("MissingCode")
    )

    assert rows == []
    assert status == ""
    assert _empty_table_reason(grid_options) == (
        "No imported playlist has the code MissingCode."
    )
    assert generation is None
    assert disabled is True


def test_playlist_scenarios_page_handles_missing_playlist_code():
    rows, status, generation, disabled, grid_options = (
        playlist_scenarios.load_playlist_scenario_rows(None)
    )

    assert rows == []
    assert status == ""
    assert _empty_table_reason(grid_options) == (
        "Select a playlist from the Playlists page."
    )
    assert generation is None
    assert disabled is True


def test_playlist_scenarios_page_says_a_playlist_has_no_scenarios(monkeypatch):
    """No fill starts for it, and an unset username says nothing about it."""
    playlist = PlaylistData(name="Empty", code="EmptyCode", scenarios=[])
    monkeypatch.setattr(data_service, "playlist_database", {playlist.code: playlist})
    monkeypatch.setattr(
        playlist_scenarios,
        "start_playlist_scenario_fill",
        lambda *_args, **_kwargs: pytest.fail("no scenarios leaves nothing to fill"),
    )

    rows, status, generation, disabled, grid_options = (
        playlist_scenarios.load_playlist_scenario_rows(playlist.code)
    )

    assert rows == []
    assert status == ""
    assert _empty_table_reason(grid_options) == "This playlist has no scenarios."
    assert generation is None
    assert disabled is True


@pytest.mark.parametrize("username", ["", "MingoDynasty"])
def test_a_playlist_deleted_before_its_rows_are_built_is_reported(
    monkeypatch, username
):
    """The real builder looks the playlist up again and returns no rows."""
    playlist = PlaylistData(
        name="Voltaic Benchmarks",
        code="KovaaKsTestCode",
        scenarios=[Scenario(name="First")],
    )
    database = {playlist.code: playlist}
    monkeypatch.setattr(data_service, "playlist_database", database)
    settings_service.save_settings({"kovaaks_username": username})
    take_snapshot = playlist_scenarios.take_typical_snapshot

    def delete_then_take_snapshot(names):
        database.clear()
        return take_snapshot(names)

    monkeypatch.setattr(
        playlist_scenarios, "take_typical_snapshot", delete_then_take_snapshot
    )

    rows, status, generation, disabled, grid_options = (
        playlist_scenarios.load_playlist_scenario_rows(playlist.code)
    )

    assert rows == []
    assert status == ""
    assert _empty_table_reason(grid_options) == (
        "No imported playlist has the code KovaaKsTestCode."
    )
    assert generation is None
    assert disabled is True


@pytest.mark.parametrize("page", ["overview", "scenarios"])
def test_an_empty_playlist_table_draws_the_apps_reason(page):
    """A name the assets script doesn't define would draw no reason at all."""
    grid = (
        playlists.layout().children[-1]
        if page == "overview"
        else playlist_scenarios.layout("KovaaKsTestCode").children[-1]
    )

    component = grid.dashGridOptions["noRowsOverlayComponent"]
    assets = Path(__file__).resolve().parents[1] / "assets"
    script = (assets / "dashAgGridComponentFunctions.js").read_text(encoding="utf-8")
    assert f"dagcomponentfuncs.{component} = function" in script
    # Suppressed, the reason would not be drawn either.
    assert "suppressOverlays" not in grid.dashGridOptions


@pytest.mark.parametrize("page", ["overview", "scenarios"])
def test_a_playlist_table_has_a_live_region_for_its_reason(page):
    """A live region added with its text already in it is not read out."""
    layout = (
        playlists.layout()
        if page == "overview"
        else playlist_scenarios.layout("KovaaKsTestCode")
    )
    announcer, grid = layout.children[-2:]

    assert announcer.id == f"{grid.id}-empty-reason"
    assert announcer.role == "status"
    assert getattr(announcer, "children", None) is None


@pytest.mark.parametrize(
    ("page", "expected"),
    [
        ("overview", "No playlists match the filter."),
        ("scenarios", "No scenarios match the filter."),
    ],
)
def test_a_playlist_table_says_the_filter_matches_no_row(page, expected):
    grid = (
        playlists.layout().children[-1]
        if page == "overview"
        else playlist_scenarios.layout("KovaaKsTestCode").children[-1]
    )

    params = grid.dashGridOptions["overlayComponentParams"]
    assert params == {"noMatchingRows": {"overlayText": expected}}


def test_playlist_fill_registration_race_clears_pending_cells(monkeypatch):
    playlist = PlaylistData(
        name="Voltaic Benchmarks",
        code="KovaaKsTestCode",
        scenarios=[Scenario(name="First")],
    )
    monkeypatch.setattr(data_service, "playlist_database", {playlist.code: playlist})
    settings_service.save_settings({"kovaaks_username": "MingoDynasty"})
    monkeypatch.setattr(
        playlist_scenarios,
        "build_playlist_scenario_rank_rows",
        lambda _code, _token, *, typical: [
            {
                "scenario": "First",
                "position_pending": True,
                "total_pending": True,
                "percentile_pending": True,
            }
        ],
    )
    monkeypatch.setattr(
        playlist_scenarios,
        "start_playlist_scenario_fill",
        lambda *_args, **_kwargs: False,
    )

    rows, status, generation, disabled, _grid_options = (
        playlist_scenarios.load_playlist_scenario_rows(playlist.code)
    )

    assert rows[0]["position_pending"] is False
    assert rows[0]["total_pending"] is False
    assert rows[0]["percentile_pending"] is False
    assert status == "Update interrupted"
    assert generation is None
    assert disabled is True


def test_playlist_scenarios_without_a_username_skips_the_fill_and_says_so(monkeypatch):
    # Every lookup would short-circuit offline, so the fill would fetch nothing
    # and end in a red "couldn't update N of N" toast. Skip it and state the
    # condition in the status line instead.
    playlist = PlaylistData(
        name="Voltaic Benchmarks",
        code="KovaaKsTestCode",
        scenarios=[Scenario(name="First")],
    )
    monkeypatch.setattr(data_service, "playlist_database", {playlist.code: playlist})
    monkeypatch.setattr(
        playlist_scenarios,
        "build_playlist_scenario_rank_rows",
        lambda _code, _token, *, typical: [
            {
                "scenario": "First",
                "position_display": "N/A",
                "total_display": "N/A",
                "percentile_display": "N/A",
                "position_pending": True,
                "total_pending": True,
                "percentile_pending": True,
            }
        ],
    )
    monkeypatch.setattr(
        playlist_scenarios,
        "start_playlist_scenario_fill",
        lambda *_args, **_kwargs: pytest.fail(
            "an unset username must not start a fill"
        ),
    )

    rows, status, generation, disabled, _grid_options = (
        playlist_scenarios.load_playlist_scenario_rows(playlist.code)
    )

    assert rows[0]["position_display"] == "N/A"
    assert rows[0]["total_display"] == "N/A"
    assert rows[0]["percentile_display"] == "N/A"
    # Nothing may be left animating for a fill that will never run.
    assert rows[0]["position_pending"] is False
    assert rows[0]["total_pending"] is False
    assert rows[0]["percentile_pending"] is False
    assert generation is None
    assert disabled is True
    text, anchor, period = status
    assert text == "Positions unavailable. Set your KovaaK's username in "
    assert isinstance(anchor, dmc.Anchor)
    assert anchor.href == "/settings"
    assert anchor.children == "Settings"
    assert period == "."


def test_playlist_scenarios_without_a_username_registers_no_fill(monkeypatch):
    # The real service, not a fake: an empty registry is what guarantees no
    # later interval drain finds fill work to do.
    playlist = PlaylistData(
        name="Voltaic Benchmarks",
        code="KovaaKsTestCode",
        scenarios=[Scenario(name="First")],
    )
    monkeypatch.setattr(data_service, "playlist_database", {playlist.code: playlist})
    monkeypatch.setattr(
        playlist_scenarios,
        "build_playlist_scenario_rank_rows",
        lambda _code, _token, *, typical: [{"scenario": "First"}],
    )
    registered_before = set(playlist_scenarios_service._FILL_REGISTRY)

    _rows, _status, generation, *_ = playlist_scenarios.load_playlist_scenario_rows(
        playlist.code
    )

    assert generation is None
    assert set(playlist_scenarios_service._FILL_REGISTRY) == registered_before


def _fill_drain(
    *,
    terminal="complete",
    consuming=True,
    updates=None,
    done=3,
    unknown=0,
    stale=0,
    total=3,
):
    return playlist_scenarios.PlaylistScenarioFillDrain(
        generation_token="generation-1",
        updates=updates or [],
        done_count=done,
        unknown_count=unknown,
        stale_count=stale,
        total=total,
        terminal=terminal,
        consuming_terminal=consuming,
    )


def test_playlist_fill_drain_guards_phantom_initial_call(monkeypatch):
    monkeypatch.setattr(
        playlist_scenarios,
        "drain_playlist_scenario_fill",
        lambda _token: pytest.fail("missing tokens must not touch the registry"),
    )

    result = playlist_scenarios.drain_playlist_scenario_rows(0, None)

    assert result == (no_update, no_update)


def test_playlist_fill_terminal_tick_applies_updates_and_status_reasserts(
    monkeypatch,
):
    consuming = _fill_drain(
        updates=[{"scenario": "First"}],
        unknown=1,
        stale=1,
    )
    # consuming_terminal is a service-side flag the page no longer reads --
    # kept here only so the fixture matches what a later tick really returns.
    post_consumption = _fill_drain(
        consuming=False,
        unknown=1,
        stale=1,
    )
    drains = iter([consuming, post_consumption])
    monkeypatch.setattr(
        playlist_scenarios,
        "drain_playlist_scenario_fill",
        lambda _token: next(drains),
    )

    first = playlist_scenarios.drain_playlist_scenario_rows(1, "generation-1")
    second = playlist_scenarios.drain_playlist_scenario_rows(2, "generation-1")

    assert first[0] == {"update": [{"scenario": "First"}]}
    assert first[1] == (
        "1 of 3 positions unavailable · 1 from cache · KovaaK's unreachable"
    )
    assert second[0] is no_update
    assert second[1] == first[1]


def test_playlist_fill_drain_declares_no_notification_output():
    """The fill reports degradation in the status line, never a toast.

    Keyed by an output this callback writes, so it survives the dependency
    list growing around it.
    """
    spec = next(
        spec
        for key, spec in GLOBAL_CALLBACK_MAP.items()
        if "playlist-scenarios-grid.rowTransaction" in key
    )

    assert "notification-container" not in {dep.component_id for dep in spec["output"]}


def test_playlist_fill_cancelled_tick_finalizes_the_status(monkeypatch):
    cancelled = _fill_drain(
        terminal="cancelled",
        updates=[
            {
                "scenario": "First",
                "position_pending": False,
                "total_pending": False,
                "percentile_pending": False,
            }
        ],
        done=1,
        total=3,
    )
    monkeypatch.setattr(
        playlist_scenarios,
        "drain_playlist_scenario_fill",
        lambda _token: cancelled,
    )

    transaction, status = playlist_scenarios.drain_playlist_scenario_rows(
        1, "generation-1"
    )

    assert transaction == {"update": cancelled.updates}
    assert status == "Update interrupted · 1 of 3 refreshed"


def test_playlist_scenarios_table_includes_local_stat_columns():
    fields = [column["field"] for column in playlist_scenarios.TABLE_COLUMN_DEFS]

    assert "last_played_sort" in fields
    assert "runs_sort" in fields
    assert "pb_score_sort" in fields


def test_playlist_scenarios_scenario_run_history_href_url_encodes_values():
    href = playlist_scenarios.scenario_run_history_href(
        "VT Pasu & Friends",
        "Code/One",
    )

    assert href == "/run-history?playlist_code=Code%2FOne&scenario=VT+Pasu+%26+Friends"


def test_a_link_that_names_no_playlist_leaves_the_parameter_out():
    """A run toast's link: the shell does not know the page's Playlist filter."""
    href = playlist_scenarios.scenario_run_history_href(
        "VT Pasu & Friends",
        run_id="VT Pasu & Friends - Challenge - 2026.10.13-18.00.00 Stats.csv",
    )

    assert href == (
        "/run-history?scenario=VT+Pasu+%26+Friends"
        "&run=VT+Pasu+%26+Friends+-+Challenge+-+2026.10.13-18.00.00+Stats.csv"
    )
    assert playlist_scenarios.scenario_run_history_href("Plain") == (
        "/run-history?scenario=Plain"
    )


def test_a_link_can_name_a_playlist_and_a_run():
    href = playlist_scenarios.scenario_run_history_href(
        "Plain", "Code/One", run_id="run.csv"
    )

    assert href == "/run-history?playlist_code=Code%2FOne&scenario=Plain&run=run.csv"


def test_playlist_scenarios_last_played_uses_defined_nulls_last_comparator():
    column = next(
        column
        for column in playlist_scenarios.TABLE_COLUMN_DEFS
        if column["field"] == "last_played_sort"
    )

    assert column["comparator"] == {"function": "nullsLastComparator"}


def test_playlist_scenarios_last_played_has_immediate_tooltip_affordance():
    column = next(
        column
        for column in playlist_scenarios.TABLE_COLUMN_DEFS
        if column["field"] == "last_played_sort"
    )
    grid = playlist_scenarios.layout("KovaaKsTestCode").children[-1]

    assert column["cellClass"] == {
        "function": "params.value == null ? null : 'cell-tooltip-affordance'"
    }
    assert column["tooltipValueGetter"] == {
        "function": (
            "params.value == null ? null : absoluteTime(params.value, 'Never')"
        )
    }
    assert grid.dashGridOptions["tooltipShowDelay"] == 0


def test_playlist_scenarios_rank_columns_use_explicit_pending_flags():
    columns = {
        column["field"]: column for column in playlist_scenarios.TABLE_COLUMN_DEFS
    }

    assert columns["position_sort"]["valueFormatter"] == {
        "function": "params.data.position_pending ? '' : params.data.position_display"
    }
    assert columns["position_sort"]["cellClass"] == {
        "function": "params.data.position_pending ? 'playlist-cell-pending' : null"
    }
    assert "total_pending" in columns["total_sort"]["valueFormatter"]["function"]
    assert (
        "percentile_pending" in columns["percentile_sort"]["valueFormatter"]["function"]
    )


def test_playlist_scenarios_table_includes_personal_best_metadata_columns():
    columns = {
        column["field"]: column for column in playlist_scenarios.TABLE_COLUMN_DEFS
    }

    assert columns["pb_timestamp_sort"]["headerName"] == "PB Date"
    assert columns["pb_cm360_sort"]["headerName"] == "PB cm/360"
    assert columns["pb_accuracy_sort"]["headerName"] == "PB Accuracy"


def test_playlist_scenarios_pb_date_mirrors_last_played_look_and_feel():
    fields = [column["field"] for column in playlist_scenarios.TABLE_COLUMN_DEFS]
    column = playlist_scenarios.TABLE_COLUMN_DEFS[fields.index("pb_timestamp_sort")]

    # The timestamp qualifies the PB Score beside it, so it sits directly after.
    assert fields.index("pb_timestamp_sort") == fields.index("pb_score_sort") + 1
    # Null copy is "N/A" to match the row's other PB columns, not "Never".
    assert column["valueFormatter"] == {"function": "relativeTime(params.value, 'N/A')"}
    assert column["tooltipValueGetter"] == {
        "function": ("params.value == null ? null : absoluteTime(params.value, 'N/A')")
    }
    assert column["cellClass"] == {
        "function": "params.value == null ? null : 'cell-tooltip-affordance'"
    }
    assert column["comparator"] == {"function": "nullsLastComparator"}
    assert "pb_timestamp_sort" in playlist_scenarios.AUTO_SIZE_COLUMN_KEYS


def test_playlist_scenarios_header_tooltips_cover_exactly_the_jargon_columns():
    # Pin the exact set so adding a column forces a conscious tooltip decision.
    fields_with_header_tooltip = {
        column["field"]
        for column in (
            *playlist_scenarios.TABLE_COLUMN_DEFS,
            *playlist_scenarios.BENCHMARK_COLUMN_DEFS,
            playlist_scenarios.TYPICAL_SCORE_COLUMN_DEF,
            playlist_scenarios.TYPICAL_RANK_COLUMN_DEF,
        )
        if "headerTooltip" in column
    }

    assert fields_with_header_tooltip == {
        "leaderboard_id",
        "tier_sort",
        "next_tier_sort",
        "percentile_sort",
        "pb_cm360_sort",
        "typical_score_sort",
        "typical_tier_sort",
    }


@pytest.mark.parametrize(
    "playlist_code", ["KovaaKsPlaylistCode", "KovaaKsBenchmarkCode"]
)
def test_playlist_scenarios_grid_sizes_to_its_first_rendered_rows(
    benchmark_playlists, playlist_code
):
    grid = playlist_scenarios.layout(playlist_code).children[-1]
    props = grid.to_plotly_json()["props"]

    # Dash supplies the rows after the grid initializes. The wrapper's
    # ``columnSize`` fits empty columns and does not fit them again on arrival.
    assert props["columnSize"] == "autoSize"
    assert props["columnSizeOptions"] == playlist_scenarios.COLUMN_SIZE_OPTIONS
    assert grid.dashGridOptions["autoSizeStrategy"] == {
        "type": "fitCellContents",
        "colIds": playlist_scenarios.AUTO_SIZE_COLUMN_KEYS,
        "skipHeader": False,
    }


def test_playlist_scenarios_grid_has_no_initial_row_data():
    ag_grid = playlist_scenarios.layout("KovaaKsTestCode").children[-1]

    assert "rowData" not in ag_grid.to_plotly_json()["props"]


def test_playlist_scenarios_grid_keeps_loading_until_its_columns_and_rows_are_ready():
    grid = playlist_scenarios.layout("KovaaKsTestCode").children[-1]

    assert grid.dashGridOptions["loading"] is True
    assert "columns-pending" in grid.className.split()
    stylesheet = STYLESHEET.read_text(encoding="utf-8")
    selector = ".playlist-scenarios-grid.columns-pending :is(.ag-header, .ag-body)"
    body = stylesheet.split(selector + " {", 1)[1].split("}", 1)[0]
    # Hiding the root would hide its loading overlay too; display:none would
    # leave no rendered cells for the Columns callback to size.
    assert body.strip() == "visibility: hidden;"


def test_playlist_scenarios_grid_uses_bounded_viewport_layout():
    page = playlist_scenarios.layout("KovaaKsTestCode")
    ag_grid = page.children[-1]

    assert page.className == "page-fill-column"
    assert "domLayout" not in ag_grid.dashGridOptions
    assert ag_grid.style == {
        "flex": 1,
        "height": "100%",
        "width": "100%",
        "minHeight": 300,
    }
    assert ag_grid.dashGridOptions["getRowId"] == {
        "function": ("params.data.generation_token + ':' + params.data.playlist_order")
    }


def test_playlist_scenarios_layout_includes_relative_time_refresh_interval():
    page = playlist_scenarios.layout("KovaaKsTestCode")
    children_by_id = {getattr(child, "id", None): child for child in page.children}

    interval = children_by_id["playlist-scenarios-relative-time-interval"]

    assert "playlist-scenarios-relative-time-refresh" in children_by_id
    assert interval.interval == 30_000
    assert interval.n_intervals == 0


def test_playlist_scenarios_layout_includes_enable_only_fill_interval():
    page = playlist_scenarios.layout("KovaaKsTestCode")
    children_by_id = {getattr(child, "id", None): child for child in page.children}

    interval = children_by_id["playlist-scenarios-fill-interval"]

    assert "playlist-scenarios-generation" in children_by_id
    assert interval.interval == 1_000
    assert interval.n_intervals == 0
    assert interval.disabled is True


def test_playlist_scenarios_scenario_column_fills_remaining_width():
    column = next(
        column
        for column in playlist_scenarios.TABLE_COLUMN_DEFS
        if column["field"] == "scenario"
    )

    assert column["flex"] == 1
    assert column["maxWidth"] == 400
    # Link styling rides on the anchor the renderer emits, not the cell. The
    # cell's one class carries the pointer, and no link styling.
    assert column["cellRenderer"] == "ScenarioLink"
    assert column["cellClass"] == "cell-navigates"
    assert "scenario" not in playlist_scenarios.AUTO_SIZE_COLUMN_KEYS


# --- the scenario table's sort lives in the page URL as ?sort= ---


def _scenario_grid(page):
    return next(
        component
        for component in _walk_components(page)
        if getattr(component, "id", None) == "playlist-scenarios-grid"
    )


def _sort_seeds(page) -> dict[str, tuple[str | None, int | None]]:
    """Map each column the page seeds with an opening sort to its seed."""
    return {
        column["field"]: (column.get("initialSort"), column.get("initialSortIndex"))
        for column in _scenario_grid(page).columnDefs
        if "initialSort" in column or "initialSortIndex" in column
    }


@pytest.mark.parametrize(
    "query",
    [
        pytest.param({}, id="absent"),
        pytest.param({"sort": None}, id="none"),
        pytest.param({"sort": ""}, id="empty"),
        pytest.param({"sort": ["percentile.desc", "runs.asc"]}, id="repeated"),
        pytest.param({"sort": "garbage"}, id="garbage"),
        pytest.param({"sort": "nope.desc"}, id="unknown-name"),
        pytest.param({"sort": "percentile_sort.desc"}, id="column-id-not-name"),
        pytest.param({"sort": "percentile"}, id="no-direction"),
        pytest.param({"sort": "percentile."}, id="empty-direction"),
        pytest.param({"sort": "percentile.up"}, id="bad-direction"),
        pytest.param({"sort": "Percentile.desc"}, id="name-case"),
        pytest.param({"sort": "percentile.DESC"}, id="direction-case"),
        pytest.param({"sort": " percentile.desc"}, id="whitespace"),
        pytest.param({"sort": "percentile.desc.asc"}, id="extra-dot"),
        pytest.param({"sort": "percentile.desc,percentile.asc"}, id="duplicate"),
        pytest.param(
            {
                "sort": ",".join(
                    [f"{name}.asc" for name in playlist_scenarios.SORT_URL_NAMES]
                    + ["runs.desc"]
                )
            },
            id="more-entries-than-columns",
        ),
        pytest.param({"sort": "percentile.desc,nope.asc"}, id="valid-then-invalid"),
        pytest.param({"sort": "nope.asc,percentile.desc"}, id="invalid-then-valid"),
        pytest.param({"sort": "percentile.desc,"}, id="trailing-comma"),
    ],
)
def test_playlist_scenarios_invalid_sort_opens_the_table_unsorted(query):
    page = playlist_scenarios.layout("KovaaKsTestCode", **query)

    assert _sort_seeds(page) == {}


def test_playlist_scenarios_sort_seeds_the_named_columns_in_priority_order():
    page = playlist_scenarios.layout(
        "KovaaKsTestCode", sort="percentile.desc,pb-score.asc"
    )

    assert _sort_seeds(page) == {
        "percentile_sort": ("desc", 0),
        "pb_score_sort": ("asc", 1),
    }
    # ``sort`` would come back whenever the defs were sent again; only the
    # ``initial*`` pair leaves later header clicks alone.
    for column_defs in (
        _scenario_grid(page).columnDefs,
        playlist_scenarios.TABLE_COLUMN_DEFS,
    ):
        assert not any(
            "sort" in column or "sortIndex" in column for column in column_defs
        )


def test_playlist_scenarios_sorted_layout_leaves_the_shared_column_defs_alone():
    snapshot = copy.deepcopy(playlist_scenarios.TABLE_COLUMN_DEFS)

    first = _scenario_grid(
        playlist_scenarios.layout("KovaaKsTestCode", sort="percentile.desc")
    ).columnDefs
    second = _scenario_grid(
        playlist_scenarios.layout("KovaaKsTestCode", sort="runs.asc")
    ).columnDefs

    assert playlist_scenarios.TABLE_COLUMN_DEFS == snapshot
    first_ids = {id(column) for column in first}
    assert not first_ids & {id(column) for column in second}
    assert not first_ids & {
        id(column) for column in playlist_scenarios.TABLE_COLUMN_DEFS
    }


def test_playlist_scenarios_sort_names_cover_every_sortable_column_once(
    benchmark_playlists,
):
    # The names are address-bar copy the maintainer ruled verbatim, and saved
    # links depend on them, so pin them exactly.
    assert playlist_scenarios.SORT_URL_NAMES == {
        "scenario": "scenario",
        "last-played": "last_played_sort",
        "runs": "runs_sort",
        "position": "position_sort",
        "total-players": "total_sort",
        "percentile": "percentile_sort",
        "pb-score": "pb_score_sort",
        "rank": "tier_sort",
        "next-rank": "next_tier_sort",
        "typical-score": "typical_score_sort",
        "typical-rank": "typical_tier_sort",
        "pb-date": "pb_timestamp_sort",
        "pb-cm360": "pb_cm360_sort",
        "pb-accuracy": "pb_accuracy_sort",
    }
    # Every sortable column has a name. A sortable column without one would
    # stop the address writer for as long as it was sorted.
    sortable_column_ids = [
        column["field"]
        for column in (
            *playlist_scenarios.TABLE_COLUMN_DEFS,
            *playlist_scenarios.BENCHMARK_COLUMN_DEFS,
            playlist_scenarios.TYPICAL_SCORE_COLUMN_DEF,
            playlist_scenarios.TYPICAL_RANK_COLUMN_DEF,
        )
        if column["sortable"]
    ]
    assert sorted(playlist_scenarios.SORT_URL_NAMES.values()) == sorted(
        sortable_column_ids
    )
    for name, column_id in playlist_scenarios.SORT_URL_NAMES.items():
        page = playlist_scenarios.layout(BENCHMARK_CODE, sort=f"{name}.desc")
        assert _sort_seeds(page) == {column_id: ("desc", 0)}


# --- a benchmark's table adds Rank and Next Rank ---

BENCHMARK_CODE = "KovaaKsBenchmarkCode"
PLAIN_PLAYLIST_CODE = "KovaaKsPlaylistCode"


@pytest.fixture
def benchmark_playlists(monkeypatch):
    """Serve one benchmark and one plain playlist by code."""
    ladder = [Rank(name="Iron", color="#ffffff", threshold=100)]
    playlists_by_code = {
        BENCHMARK_CODE: PlaylistData(
            name="Test Benchmark",
            code=BENCHMARK_CODE,
            scenarios=[Scenario(name="First", ranks=ladder), Scenario(name="Second")],
        ),
        PLAIN_PLAYLIST_CODE: PlaylistData(
            name="Test Playlist",
            code=PLAIN_PLAYLIST_CODE,
            scenarios=[Scenario(name="First")],
        ),
    }
    monkeypatch.setattr(data_service, "playlist_database", playlists_by_code)


def _column_fields(page) -> list[str]:
    return [column["field"] for column in _scenario_grid(page).columnDefs]


def test_playlist_scenarios_benchmark_table_puts_rank_columns_after_pb_score(
    benchmark_playlists,
):
    benchmark_fields = _column_fields(playlist_scenarios.layout(BENCHMARK_CODE))
    plain_fields = _column_fields(playlist_scenarios.layout(PLAIN_PLAYLIST_CODE))
    unknown_fields = _column_fields(playlist_scenarios.layout("KovaaKsMissingCode"))

    assert benchmark_fields == [
        "scenario",
        "leaderboard_id",
        "last_played_sort",
        "runs_sort",
        "position_sort",
        "total_sort",
        "percentile_sort",
        "pb_score_sort",
        "tier_sort",
        "next_tier_sort",
        "typical_score_sort",
        "typical_tier_sort",
        "pb_timestamp_sort",
        "pb_cm360_sort",
        "pb_accuracy_sort",
    ]
    # A playlist has no ranks, so Typical Score follows PB Score alone.
    plain_expected = [
        field
        for field in benchmark_fields
        if field not in {"tier_sort", "next_tier_sort", "typical_tier_sort"}
    ]
    assert plain_fields == plain_expected
    assert unknown_fields == plain_expected


def _evxl_links(page) -> list:
    return [
        component
        for component in _walk_components(page)
        if getattr(component, "id", None) == "playlist-scenarios-evxl-link"
    ]


def test_playlist_scenarios_benchmark_header_links_its_evxl_page(
    benchmark_playlists, monkeypatch
):
    asked = []

    def fake_url(playlist_code, steam_id):
        asked.append((playlist_code, steam_id))
        return "https://evxl.app/u/7656/Test%20Benchmark/Easy"

    monkeypatch.setattr(playlist_scenarios, "evxl_benchmark_url", fake_url)
    monkeypatch.setattr(playlist_scenarios, "get_steam_id", lambda: "7656")

    (link,) = _evxl_links(playlist_scenarios.layout(BENCHMARK_CODE))

    assert asked == [(BENCHMARK_CODE, "7656")]
    # dmc.Anchor would percent-decode the href in the browser, which splits a
    # benchmark name holding an encoded slash into two path segments.
    assert isinstance(link, html.A)
    assert link.href == "https://evxl.app/u/7656/Test%20Benchmark/Easy"
    # A new tab, so the table and its streamed positions stay open.
    assert link.target == "_blank"


def test_playlist_scenarios_evxl_link_is_a_named_icon(benchmark_playlists, monkeypatch):
    monkeypatch.setattr(
        playlist_scenarios,
        "evxl_benchmark_url",
        lambda _code, _steam_id: "https://evxl.app/benchmarks/Test%20Benchmark",
    )

    page = playlist_scenarios.layout(BENCHMARK_CODE)
    (link,) = _evxl_links(page)
    (tooltip,) = [
        component
        for component in _walk_components(page)
        if isinstance(component, dmc.Tooltip) and component.children is link
    ]
    icon = link.children

    # The bundled file: an address on evxl.app here would make every benchmark
    # page contact Evxl.
    assert isinstance(icon, html.Img)
    assert icon.src == "/assets/icons/evxl-logo.png"
    # The logo is hidden from assistive technology and the link holds no text,
    # so the label is its only name, and the tooltip shows the same words.
    assert link.to_plotly_json()["props"]["aria-label"] == "View on Evxl"
    assert tooltip.label == "View on Evxl"
    assert tooltip.events["focus"] is True
    # Mantine's keyboard focus ring. A plain anchor without this class falls
    # back to the browser's ring, which can't be seen on the dark theme.
    assert "mantine-focus-auto" in link.className.split()


def test_playlist_scenarios_benchmark_without_an_evxl_page_gets_no_link(
    benchmark_playlists, monkeypatch
):
    monkeypatch.setattr(
        playlist_scenarios, "evxl_benchmark_url", lambda _code, _steam_id: None
    )

    assert _evxl_links(playlist_scenarios.layout(BENCHMARK_CODE)) == []


def test_playlist_scenarios_plain_playlist_gets_no_evxl_link(
    benchmark_playlists, monkeypatch
):
    # Even for a code Evxl lists: the link goes with the rank columns.
    monkeypatch.setattr(
        playlist_scenarios,
        "evxl_benchmark_url",
        lambda _code, _steam_id: "https://evxl.app/benchmarks/Anything",
    )

    assert _evxl_links(playlist_scenarios.layout(PLAIN_PLAYLIST_CODE)) == []


def test_playlist_scenarios_rank_column_defs():
    rank, next_rank = playlist_scenarios.BENCHMARK_COLUMN_DEFS

    assert rank == {
        "headerName": "Rank",
        "field": "tier_sort",
        "headerTooltip": (
            "The highest rank your PB score has reached on this scenario."
        ),
        "valueFormatter": {"function": "params.data.tier_display"},
        "tooltipValueGetter": {
            "function": "params.data.tier_sort ? params.data.tier_display : null"
        },
        "comparator": {"function": "nullsLastComparator"},
        "sortable": True,
        "minWidth": 100,
        "maxWidth": 240,
    }
    assert next_rank["headerName"] == "Next Rank"
    assert next_rank["field"] == "next_tier_sort"
    assert next_rank["maxWidth"] == 320
    # One header for both measures the column holds, on every benchmark table.
    assert next_rank["headerTooltip"] == (
        "How much your PB score has to grow to reach the next rank. A row that "
        'reads "faster" is a scenario scored by completion time, and shows how '
        "much faster you have to finish than your PB. Lower is closer."
    )
    assert next_rank["valueFormatter"] == {"function": "params.data.next_tier_display"}
    # The cell tooltip, and its affordance, exist only when the row has one.
    assert next_rank["tooltipValueGetter"] == {
        "function": "params.data.next_tier_tooltip"
    }
    assert next_rank["cellClass"] == {
        "function": (
            "params.data.next_tier_tooltip == null ? null : 'cell-tooltip-affordance'"
        )
    }
    assert next_rank["comparator"] == {"function": "nullsLastComparator"}
    assert {"tier_sort", "next_tier_sort"} <= set(
        playlist_scenarios.AUTO_SIZE_COLUMN_KEYS
    )


def test_playlist_scenarios_next_rank_sort_seeds_a_benchmark(benchmark_playlists):
    page = playlist_scenarios.layout(BENCHMARK_CODE, sort="next-rank.asc")

    assert _sort_seeds(page) == {"next_tier_sort": ("asc", 0)}


@pytest.mark.parametrize(
    "code", [PLAIN_PLAYLIST_CODE, "KovaaKsMissingCode"], ids=["plain", "unknown"]
)
@pytest.mark.parametrize(
    "sort",
    [
        "rank.asc",
        "next-rank.asc",
        "percentile.desc,next-rank.asc",
        "typical-rank.asc",
        "typical-score.desc,typical-rank.asc",
    ],
)
def test_playlist_scenarios_rank_sort_opens_a_plain_table_unsorted(
    benchmark_playlists, code, sort
):
    page = playlist_scenarios.layout(code, sort=sort)

    assert _sort_seeds(page) == {}


def test_playlist_scenarios_typical_score_sort_seeds_a_plain_table(
    benchmark_playlists,
):
    page = playlist_scenarios.layout(PLAIN_PLAYLIST_CODE, sort="typical-score.asc")

    assert _sort_seeds(page) == {"typical_score_sort": ("asc", 0)}


def test_playlist_scenarios_typical_column_defs():
    score = playlist_scenarios.TYPICAL_SCORE_COLUMN_DEF
    rank = playlist_scenarios.TYPICAL_RANK_COLUMN_DEF

    assert score["headerName"] == "Typical Score"
    assert score["headerTooltip"] == (
        "The median of your last 20 runs of this scenario, or of all your runs if "
        "you have fewer. A clock beside the number means fewer than 10 of those "
        "runs are from the last 30 days, so it may be out of date."
    )
    assert rank["headerName"] == "Typical Rank"
    assert rank["headerTooltip"] == (
        "The highest rank your typical score reaches on this scenario, and how far "
        "it is toward the next rank. The percent rounds down, so 0% can be just "
        "above the rank's threshold. Lower is weaker on this benchmark's rank "
        "ladder."
    )
    for column, prefix, tooltip in (
        (score, "typical_score", "TypicalScoreTooltip"),
        (rank, "typical_tier", "TypicalRankTooltip"),
    ):
        # The field is the sort key; the cell shows the row's own text.
        assert column["field"] == f"{prefix}_sort"
        assert column["valueFormatter"] == {"function": f"params.data.{prefix}_display"}
        assert column["cellRenderer"] == "TypicalCell"
        assert column["cellRendererParams"] == {"notRecentText": "Not recent"}
        assert column["tooltipComponent"] == tooltip
        # The underline only where the row has a hover.
        assert column["cellClass"] == {
            "function": f"typicalCellClass(params, params.data.{prefix}_hover != null)"
        }
        assert column["comparator"] == {"function": "nullsLastComparator"}
        assert column["sortable"] is True
        assert column["field"] in playlist_scenarios.AUTO_SIZE_COLUMN_KEYS
    assert rank["tooltipValueGetter"] == {"function": "params.data.typical_tier_hover"}
    # Rank's cap; Typical Score holds only a number or "Too few runs".
    rank_def, _next_rank = playlist_scenarios.BENCHMARK_COLUMN_DEFS
    assert rank["maxWidth"] == rank_def["maxWidth"] == 240
    assert "maxWidth" not in score


def test_playlist_scenarios_grid_opens_typical_hovers_from_the_keyboard():
    grid = _scenario_grid(playlist_scenarios.layout("KovaaKsTestCode"))

    assert grid.eventListeners == {
        "cellFocused": ["showTypicalFocusTip(params)"],
        "bodyScroll": ["placeTypicalFocusTip()"],
        "gridPreDestroyed": ["hideTypicalFocusTip()"],
    }


def test_the_typical_cells_functions_are_registered_under_the_names_used():
    # A function string naming nothing fails silently: the cell would draw
    # with no mark, no class and no hover, and nothing would say why.
    script = (STYLESHEET.parent / "typicalScoreCells.js").read_text(encoding="utf-8")

    for name in (
        "dagfuncs.typicalCellClass",
        "dagfuncs.showTypicalFocusTip",
        "dagfuncs.hideTypicalFocusTip",
        "dagfuncs.placeTypicalFocusTip",
        "dagcomponentfuncs.TypicalCell",
        "dagcomponentfuncs.TypicalScoreTooltip",
        "dagcomponentfuncs.TypicalRankTooltip",
    ):
        assert f"{name} = function" in script, name
    for column_id in ("typical_score_sort", "typical_tier_sort"):
        assert f'"{column_id}"' in script


def test_an_old_typical_value_has_a_readable_grey_and_a_clock():
    lines = STYLESHEET.read_text(encoding="utf-8").splitlines()
    mark = _stylesheet_rule(".typical-old-mark")

    def color_after(selector: str) -> str:
        return lines[lines.index(f"{selector} {{") + 1].strip()

    # Each clears 4.5:1 on the plain, alternating and hovered rows.
    assert (
        color_after(".playlist-scenarios-grid .ag-cell.typical-not-recent")
        == "color: #676d75;"
    )
    assert (
        color_after(
            '[data-mantine-color-scheme="dark"] .playlist-scenarios-grid '
            ".ag-cell.typical-not-recent"
        )
        == "color: #a6a6a6;"
    )
    assert 'url("icons/material-symbols-history.svg")' in mark
    # The scenario grid's own tooltip rule sets a wider cap and plain
    # wrapping; scoped like tooltips.css, the typical hovers outrank it, so
    # an old value's Typical Rank hover keeps its second line.
    rank_tip = "[data-mantine-color-scheme] .ag-tooltip.typical-rank-tooltip {"
    assert any(
        line == rank_tip and lines[index + 1].strip() == "white-space: pre-line;"
        for index, line in enumerate(lines)
    )
    assert (STYLESHEET.parent / "icons" / "material-symbols-history.svg").is_file()


def _column_state_spec(sink_id: str):
    """Find the clientside callback on the grid's column state by its sink."""
    (spec,) = [
        spec
        for spec in GLOBAL_CALLBACK_LIST
        if {"id": "playlist-scenarios-grid", "property": "columnState"}
        in spec["inputs"]
        and spec["output"] == f"{sink_id}.data"
    ]
    return spec


def _sort_url_writer_spec():
    return _column_state_spec("playlist-scenarios-sort-sink")


def test_playlist_scenarios_sort_url_writer_replaces_the_history_entry():
    spec = _sort_url_writer_spec()
    page = playlist_scenarios.layout("KovaaKsTestCode")
    store_outputs = {
        f"{component.id}.data"
        for component in _walk_components(page)
        if isinstance(component, dcc.Store)
    }

    assert spec["clientside_function"] is not None
    assert spec["state"] == [{"id": "playlist-scenarios-code", "property": "data"}]
    assert spec["output"] in store_outputs
    source = next(
        script
        for script in GLOBAL_INLINE_SCRIPTS
        if spec["clientside_function"]["function_name"] in script
    )
    assert "history.replaceState(" in source
    assert "pushState" not in source
    # The JavaScript reads the Python name table, never a hand-copied one.
    for name, column_id in playlist_scenarios.SORT_URL_NAMES.items():
        assert f'"{column_id}": "{name}"' in source


def test_playlist_scenarios_location_receives_only_href():
    # A pathname write would push the pathname plus the Location's stale
    # search, which predates every ``?sort=`` rewrite.
    properties = {
        output.component_property.split("@")[0]
        for spec in GLOBAL_CALLBACK_MAP.values()
        for output in (
            spec["output"] if isinstance(spec["output"], list) else [spec["output"]]
        )
        if output.component_id == "playlist-scenarios-location"
    }

    assert properties == {"href"}


# --- schema_version: the visibility store's page-level surfaces ---


def test_render_visibility_alert_hidden_when_the_store_is_usable(monkeypatch):
    monkeypatch.setattr(playlists, "get_visibility_store_message", lambda: "")

    class_name, text = playlists.render_visibility_alert(True, 0)

    assert class_name == playlists.VISIBILITY_ALERT_HIDDEN_CLASS
    assert text == ""


def test_render_visibility_alert_shows_the_store_message(monkeypatch):
    """The seed fallback looks exactly like a first run; only this says otherwise."""
    monkeypatch.setattr(
        playlists,
        "get_visibility_store_message",
        lambda: (
            "The playlist visibility file isn't valid JSON. File: playlist_visibility.json"
        ),
    )

    class_name, text = playlists.render_visibility_alert(True, 1)

    assert class_name == ""
    assert (
        text
        == "The playlist visibility file isn't valid JSON. File: playlist_visibility.json"
    )


def test_a_refused_visibility_toggle_reports_and_leaves_the_rows_alone(monkeypatch):
    """Nothing was written, so a row rebuild would only redraw the old state."""
    _trigger(monkeypatch, "playlists-overview-grid")

    def refuse(_code):
        raise UnsupportedSchemaError("written by a newer version of this app")

    monkeypatch.setattr(playlists, "toggle_playlist_visibility", refuse)
    monkeypatch.setattr(
        playlists,
        "enqueue_playlist_percentile_warmup",
        lambda _code: pytest.fail("a refused toggle must not queue warmup work"),
    )

    notifications, hidden, patch, rows_refresh = playlists.update_playlist_visibility(
        {"rowId": "UserCode", "colId": playlists.VISIBILITY_COLUMN_ID}, 4, {}
    )

    assert rows_refresh is no_update
    assert notifications[0]["color"] == "red"
    assert notifications[0]["title"] == playlists.VISIBILITY_REFUSED_TITLE
    assert "newer version of this app" in notifications[0]["message"]
    # A channel, so a second refused click re-pops the answer rather than
    # reading as a dead toggle.
    assert hidden == []
    assert _registry_writes(patch) == {
        playlists.VISIBILITY_REFUSED_CHANNEL: notifications[0]["id"]
    }

    registry = _registry_writes(patch)
    second, second_hidden, _patch, _rows = playlists.update_playlist_visibility(
        {"rowId": "UserCode", "colId": playlists.VISIBILITY_COLUMN_ID}, 4, registry
    )

    assert second[0]["id"] != notifications[0]["id"]
    assert second_hidden == [notifications[0]["id"]]


def test_an_import_still_lands_when_the_visibility_write_is_refused(monkeypatch):
    """The playlist file is already on disk, so the toast reports the split."""
    _trigger(monkeypatch, "playlists-import-button")
    monkeypatch.setattr(
        playlists, "load_playlist_from_code", lambda _code: (None, "NewCode")
    )
    monkeypatch.setattr(playlists, "get_playlist_display_label", lambda _code: "New")
    monkeypatch.setattr(playlists, "enqueue_playlist_percentile_warmup", lambda _c: 1)

    def refuse(_code):
        raise UnsupportedSchemaError("written by a newer version of this app")

    monkeypatch.setattr(playlists, "show_playlist", refuse)

    notifications, _hidden, _patch, rows_refresh, opened, value, error = (
        playlists.import_playlist(1, "NewCode", 2, {})
    )

    assert notifications[0]["color"] == "orange"
    assert notifications[0]["title"] == "Playlist imported but hidden"
    assert rows_refresh == 3
    assert (opened, value, error) == (False, "", None)


def test_a_delete_still_reports_when_the_visibility_write_is_refused(monkeypatch):
    monkeypatch.setattr(playlists, "delete_user_playlist", lambda _code: None)
    monkeypatch.setattr(playlists, "get_playlist_display_label", lambda _code: "User")

    def refuse(_code):
        raise UnsupportedSchemaError("written by a newer version of this app")

    monkeypatch.setattr(playlists, "hide_playlist", refuse)

    notifications, _hidden, _patch, rows_refresh, opened = (
        playlists.confirm_delete_playlist(1, "UserCode", 4, {})
    )

    assert notifications[0]["color"] == "green"
    assert notifications[0]["title"] == "Playlist deleted"
    assert rows_refresh == 5
    assert opened is False


# --- the Columns menu shows and hides each table's columns ---

# The columns each table's structure depends on, which its menu never lists.
OVERVIEW_STRUCTURAL_COLUMNS = {
    "name",
    playlists.VISIBILITY_COLUMN_ID,
    playlists.DELETE_COLUMN_ID,
}
SCENARIO_STRUCTURAL_COLUMNS = {"scenario"}


def _component_by_id(page, component_id):
    return next(
        component
        for component in _walk_components(page)
        if getattr(component, "id", None) == component_id
    )


def _menu_checkboxes(page, menu_id) -> list[dmc.Checkbox]:
    return [
        component
        for component in _walk_components(page)
        if isinstance(component, dmc.Checkbox)
        and isinstance(component.id, dict)
        and component.id["type"] == menu_id
    ]


def _menu_entries(page, menu_id) -> list[tuple[str, str]]:
    return [
        (checkbox.id["column"], checkbox.label)
        for checkbox in _menu_checkboxes(page, menu_id)
    ]


def _initially_shown(column_defs) -> dict[str, bool]:
    return {
        column["field"]: not column.get("initialHide", False) for column in column_defs
    }


def test_playlists_overview_columns_menu_lists_every_hideable_column_in_order():
    page = playlists.layout()
    entries = _menu_entries(page, playlists.COLUMNS_MENU_ID)

    # The labels are the proposal's Copy block: sentence case, as controls.
    assert entries == [
        ("type_display", "Type"),
        ("benchmark_id", "Benchmark ID"),
        ("played_sort", "Played"),
        ("runs_sort", "Runs"),
        ("last_played_sort", "Last played"),
        ("median_percentile_sort", "Median percentile"),
        ("lowest_percentile_sort", "Lowest percentile"),
    ]
    # Table order, with exactly the structural columns left out.
    assert [column_id for column_id, _label in entries] == [
        column["field"]
        for column in playlists.TABLE_COLUMN_DEFS
        if column["field"] not in OVERVIEW_STRUCTURAL_COLUMNS
    ]


def test_playlist_scenarios_columns_menu_lists_every_hideable_column_in_order(
    benchmark_playlists,
):
    benchmark_page = playlist_scenarios.layout(BENCHMARK_CODE)
    plain_page = playlist_scenarios.layout(PLAIN_PLAYLIST_CODE)
    benchmark_entries = _menu_entries(
        benchmark_page, playlist_scenarios.COLUMNS_MENU_ID
    )
    plain_entries = _menu_entries(plain_page, playlist_scenarios.COLUMNS_MENU_ID)

    assert benchmark_entries == [
        ("leaderboard_id", "Leaderboard ID"),
        ("last_played_sort", "Last played"),
        ("runs_sort", "Runs"),
        ("position_sort", "Position"),
        ("total_sort", "Total players"),
        ("percentile_sort", "Percentile"),
        ("pb_score_sort", "PB score"),
        ("tier_sort", "Rank"),
        ("next_tier_sort", "Next rank"),
        ("typical_score_sort", "Typical score"),
        ("typical_tier_sort", "Typical rank"),
        ("pb_timestamp_sort", "PB date"),
        ("pb_cm360_sort", "PB cm/360"),
        ("pb_accuracy_sort", "PB accuracy"),
    ]
    # Rank, Next rank and Typical rank are a benchmark's alone.
    assert plain_entries == [
        entry
        for entry in benchmark_entries
        if entry[0] not in {"tier_sort", "next_tier_sort", "typical_tier_sort"}
    ]
    for page, entries in (
        (benchmark_page, benchmark_entries),
        (plain_page, plain_entries),
    ):
        assert [column_id for column_id, _label in entries] == [
            field
            for field in _column_fields(page)
            if field not in SCENARIO_STRUCTURAL_COLUMNS
        ]


def test_columns_menu_checkbox_defaults_match_each_columns_initial_visibility(
    benchmark_playlists,
):
    overview = playlists.layout()
    benchmark_page = playlist_scenarios.layout(BENCHMARK_CODE)
    plain_page = playlist_scenarios.layout(PLAIN_PLAYLIST_CODE)

    for page, menu_id, column_defs in (
        (overview, playlists.COLUMNS_MENU_ID, playlists.TABLE_COLUMN_DEFS),
        (
            benchmark_page,
            playlist_scenarios.COLUMNS_MENU_ID,
            _scenario_grid(benchmark_page).columnDefs,
        ),
        (
            plain_page,
            playlist_scenarios.COLUMNS_MENU_ID,
            _scenario_grid(plain_page).columnDefs,
        ),
    ):
        shown = _initially_shown(column_defs)
        checkboxes = _menu_checkboxes(page, menu_id)
        assert checkboxes
        for checkbox in checkboxes:
            # Passed explicitly, never left unset: the default is half of the
            # value Dash stores, and a stored choice is dropped when it moves.
            assert checkbox.checked is shown[checkbox.id["column"]]
            assert checkbox.persistence is True

    # One default per column on both kinds of table, for the same reason.
    benchmark_defaults = {
        checkbox.id["column"]: checkbox.checked
        for checkbox in _menu_checkboxes(
            benchmark_page, playlist_scenarios.COLUMNS_MENU_ID
        )
    }
    for checkbox in _menu_checkboxes(plain_page, playlist_scenarios.COLUMNS_MENU_ID):
        assert checkbox.checked is benchmark_defaults[checkbox.id["column"]]


def test_columns_menus_keep_their_stored_choices_apart():
    assert playlists.COLUMNS_MENU_ID != playlist_scenarios.COLUMNS_MENU_ID


def test_playlists_overview_columns_button_sits_between_show_hidden_and_import():
    page = playlists.layout()
    toolbar = next(
        component
        for component in _walk_components(page)
        if isinstance(component, dmc.Group)
        and any(
            getattr(child, "id", None) == "playlists-overview-show-hidden"
            for child in component.children
        )
    )
    button = _component_by_id(page, f"{playlists.COLUMNS_MENU_ID}-button")

    assert button.children == "Columns"
    assert [type(child) for child in toolbar.children] == [
        dmc.Switch,
        dmc.Popover,
        dmc.Button,
    ]
    assert button in list(_walk_components(toolbar.children[1]))
    assert toolbar.children[2].id == "playlists-import-open-button"


def test_playlist_scenarios_columns_button_ends_the_filter_row():
    page = playlist_scenarios.layout("KovaaKsTestCode")
    filter_row = next(
        component
        for component in _walk_components(page)
        if isinstance(component, dmc.Group)
        and any(isinstance(child, dmc.Popover) for child in component.children)
    )
    button = _component_by_id(page, f"{playlist_scenarios.COLUMNS_MENU_ID}-button")

    assert button.children == "Columns"
    assert filter_row.justify == "space-between"
    assert isinstance(filter_row.children[-1], dmc.Popover)
    assert button in list(_walk_components(filter_row.children[-1]))
    # The quick filter and the status line stay together at the row's start.
    assert {
        getattr(component, "id", None)
        for component in _walk_components(filter_row.children[0])
    } >= {"playlist-scenarios-quick-filter", "playlist-scenarios-status"}


# --- the two KovaaK's ID columns, hidden until the Columns menu shows them ---

STYLESHEET = Path(__file__).resolve().parents[1] / "assets" / "stylesheet.css"


@pytest.mark.parametrize(
    ("column_defs", "column_id", "header", "tooltip", "previous_column_id"),
    [
        pytest.param(
            playlists.TABLE_COLUMN_DEFS,
            "benchmark_id",
            "Benchmark ID",
            "The number KovaaK's uses to identify this benchmark in its API.",
            "type_display",
            id="benchmark-id",
        ),
        pytest.param(
            playlist_scenarios.TABLE_COLUMN_DEFS,
            "leaderboard_id",
            "Leaderboard ID",
            "The number KovaaK's uses to identify this scenario's leaderboard "
            "in its API.",
            "scenario",
            id="leaderboard-id",
        ),
    ],
)
def test_id_column_is_hidden_unsortable_and_selectable(
    column_defs, column_id, header, tooltip, previous_column_id
):
    fields = [column["field"] for column in column_defs]
    column = column_defs[fields.index(column_id)]

    assert column["headerName"] == header
    assert column["headerTooltip"] == tooltip
    assert fields.index(column_id) == fields.index(previous_column_id) + 1
    # ``hide`` would come back whenever the column defs were sent again,
    # overriding the menu. Only ``initialHide`` leaves the user's choice alone.
    assert column["initialHide"] is True
    assert "hide" not in column
    assert column["sortable"] is False
    # Its text is selectable through the rule that covers every cell of both
    # tables, so the column carries no class of its own for it.
    assert "cellClass" not in column
    # The row carries the text to show, so nothing regroups the digits.
    assert "valueFormatter" not in column
    # Every other column is shown.
    assert all(
        "hide" not in other and "initialHide" not in other
        for other in column_defs
        if other["field"] != column_id
    )


def test_benchmark_and_typical_columns_are_shown_by_default():
    assert all(
        "hide" not in column and "initialHide" not in column
        for column in (
            *playlist_scenarios.BENCHMARK_COLUMN_DEFS,
            playlist_scenarios.TYPICAL_SCORE_COLUMN_DEF,
            playlist_scenarios.TYPICAL_RANK_COLUMN_DEF,
        )
    )


def _stylesheet_rule(selector):
    stylesheet = STYLESHEET.read_text(encoding="utf-8")
    assert stylesheet.count(f"{selector} {{") == 1, selector
    return stylesheet.split(f"{selector} {{", 1)[1].split("}", 1)[0]


def test_cell_text_is_selectable_on_both_playlist_tables():
    rule = _stylesheet_rule(
        ".playlist-overview-grid .ag-cell,\n.playlist-scenarios-grid .ag-cell"
    )

    assert "user-select: text;" in rule
    # The rule reaches a grid through its class, so each grid must carry it.
    overview = _component_by_id(playlists.layout(), "playlists-overview-grid")
    scenarios = _component_by_id(playlist_scenarios.layout(), "playlist-scenarios-grid")
    assert "playlist-overview-grid" in overview.className.split()
    assert "playlist-scenarios-grid" in scenarios.className.split()
    # The grid's own switch is refused beside merged cells, so neither grid
    # sets it.
    assert "enableCellTextSelection" not in overview.dashGridOptions
    assert "enableCellTextSelection" not in scenarios.dashGridOptions


def test_merged_group_cells_stay_unselectable():
    rule = _stylesheet_rule(
        ".playlist-scenarios-grid .ag-cell.playlist-scenario-group-cell"
    )

    assert "user-select: none;" in rule
    assert all(
        playlist_scenarios._group_column_def(column)["cellClass"]
        == "playlist-scenario-group-cell"
        for column in playlist_scenarios.GROUP_COLUMNS
    )


def test_only_the_name_cells_show_the_pointer():
    assert "cursor: pointer;" in _stylesheet_rule(".ag-cell.cell-navigates")
    # A row is no longer a click target, so it hands its cells no pointer.
    assert ".playlist-overview-grid .ag-row {" not in STYLESHEET.read_text(
        encoding="utf-8"
    )
    for column_defs, name_column in (
        (playlists.TABLE_COLUMN_DEFS, playlists.PLAYLIST_COLUMN_ID),
        (playlist_scenarios.TABLE_COLUMN_DEFS, "scenario"),
    ):
        with_pointer = [
            column["field"]
            for column in column_defs
            if column.get("cellClass") == "cell-navigates"
        ]
        assert with_pointer == [name_column]


def test_selection_guard_covers_both_playlist_grids():
    guard = (STYLESHEET.parent / "gridSelectionGuard.js").read_text(encoding="utf-8")

    # The guard finds a grid by the class its layout gives it. A renamed class
    # would switch the guard off with no error, and a drag that selects a name
    # would open its page again.
    for page_module, grid_id in (
        (playlists, "playlists-overview-grid"),
        (playlist_scenarios, "playlist-scenarios-grid"),
    ):
        grid = _component_by_id(page_module.layout(), grid_id)
        marker = grid.className.split()[-1]
        assert marker.startswith("playlist-")
        assert f".{marker}" in guard


def test_selection_guard_finds_a_name_cell_by_its_column_class():
    guard = (STYLESHEET.parent / "gridSelectionGuard.js").read_text(encoding="utf-8")

    # The guard tells a name cell from every other cell by the class its
    # column gives it. Under a renamed class no cell would match, and a
    # Ctrl+click beside a name would reach the grid again and open the name
    # in the current tab, with no error.
    for column_defs, name_column in (
        (playlists.TABLE_COLUMN_DEFS, playlists.PLAYLIST_COLUMN_ID),
        (playlist_scenarios.TABLE_COLUMN_DEFS, "scenario"),
    ):
        name_def = next(
            column for column in column_defs if column["field"] == name_column
        )
        assert f'var NAME_CELL = ".{name_def["cellClass"]}";' in guard


def test_playlists_overview_benchmark_id_cell_click_does_not_navigate():
    # A double-click to select the number is two clicks on the cell.
    assert (
        playlists.route_to_clicked_playlist(
            {"rowId": "KovaaKsTestCode", "colId": playlists.BENCHMARK_ID_COLUMN_ID}
        )
        is no_update
    )
    assert playlists.BENCHMARK_ID_COLUMN_ID == "benchmark_id"


def test_leaderboard_id_column_has_no_sort_name(benchmark_playlists):
    assert "leaderboard_id" not in playlist_scenarios.SORT_URL_NAMES.values()
    for query in ("leaderboard-id.asc", "leaderboard_id.asc"):
        page = playlist_scenarios.layout(BENCHMARK_CODE, sort=query)
        assert _sort_seeds(page) == {}


def test_id_columns_are_sized_with_the_other_content_columns():
    assert "benchmark_id" in playlists.AUTO_SIZE_COLUMN_KEYS
    assert "leaderboard_id" in playlist_scenarios.AUTO_SIZE_COLUMN_KEYS


def _columns_menu_specs(menu_id):
    checkboxes = '{"column":["ALL"],"type":"' + menu_id + '"}'
    return checkboxes, [
        spec
        for spec in GLOBAL_CALLBACK_LIST
        if {"id": checkboxes, "property": "checked"} in spec["inputs"]
    ]


@pytest.mark.parametrize(
    ("page_module", "grid_id"),
    [
        (playlists, "playlists-overview-grid"),
        (playlist_scenarios, "playlist-scenarios-grid"),
    ],
    ids=["overview", "scenarios"],
)
def test_columns_menu_callback_applies_the_checkboxes_through_the_grid_api(
    page_module, grid_id
):
    menu_id = page_module.COLUMNS_MENU_ID
    checkboxes, specs = _columns_menu_specs(menu_id)
    page = page_module.layout()
    store_outputs = {
        f"{component.id}.data"
        for component in _walk_components(page)
        if isinstance(component, dcc.Store)
    }

    # One callback per grid, over that menu's checkboxes and nothing else.
    (spec,) = specs
    assert spec["inputs"] == [{"id": checkboxes, "property": "checked"}]
    assert spec["state"] == [{"id": checkboxes, "property": "id"}]
    assert spec["output"] == f"{menu_id}-sink.data"
    assert spec["output"] in store_outputs
    # It must run as the page mounts, to apply the stored choices.
    assert spec["prevent_initial_call"] is False
    source = next(
        script
        for script in GLOBAL_INLINE_SCRIPTS
        if spec["clientside_function"]["function_name"] in script
    )
    assert f'getApiAsync("{grid_id}")' in source
    # Visibility, then the hidden columns' sort, then the quick filter, then
    # the new columns' width.
    steps = [
        source.index("gridApi.setColumnsVisible(shown, true)"),
        source.index("gridApi.setColumnsVisible(hidden, false)"),
        source.index("gridApi.applyColumnState("),
        source.index("gridApi.onFilterChanged()"),
        source.index("gridApi.autoSizeColumns(added, false)"),
    ]
    assert steps == sorted(steps)
    assert "({colId, sort: null})" in source
    # The filter re-run is unconditional. A visibility change makes AG Grid
    # drop the quick filter's cache but re-filter nothing, so a guard that
    # skipped the call would leave rows matching columns that are off screen.
    filter_call = source.index("gridApi.onFilterChanged()")
    visibility_block = source[
        source.index("gridApi.setColumnsVisible(hidden, false)") : filter_call
    ]
    assert "if (" not in visibility_block
    # Writing ``columnState`` would reorder the columns, and resending the
    # column defs would reapply the sort and visibility they declare.
    assert "columnState" not in source
    assert "columnDefs" not in source
    assert "set_props" not in source


@pytest.mark.parametrize(
    "page_module", [playlists, playlist_scenarios], ids=["overview", "scenarios"]
)
def test_columns_menu_callback_lets_only_the_newest_run_apply(page_module):
    _checkboxes, (spec,) = _columns_menu_specs(page_module.COLUMNS_MENU_ID)
    source = next(
        script
        for script in GLOBAL_INLINE_SCRIPTS
        if spec["clientside_function"]["function_name"] in script
    )

    # Each run waits for the grid on its own timer, so an older run can land
    # after a newer one. The run takes its number before it waits, and gives up
    # after the wait, before it touches the grid, unless it is still the
    # newest.
    numbered = source.index("const run = latestRun;")
    waited = source.index("await window.dash_ag_grid.getApiAsync(")
    gave_up = source.index("if (run !== latestRun) {")
    applied = source.index("gridApi.setColumnsVisible(shown, true)")
    assert numbered < waited < gave_up < applied
    assert "latestRun += 1;" in source[:numbered]
    # The counter outlives one call: it sits in the closure the source builds
    # once, never inside the callback, where every run would start from zero.
    assert source.index("let latestRun = 0;") < source.index(
        "return async (checked, ids) => {"
    )


@pytest.mark.parametrize(
    ("page_module", "grid_id"),
    [
        (playlists, "playlists-overview-grid"),
        (playlist_scenarios, "playlist-scenarios-grid"),
    ],
    ids=["overview", "scenarios"],
)
def test_grids_with_a_columns_menu_render_every_column(page_module, grid_id):
    grid = _component_by_id(page_module.layout(), grid_id)

    # With column virtualization on, a stored column choice opened the table
    # with clipped headers on every load: the grid's own autosize left each
    # column that the choice had just brought into the window at its minimum
    # width. With every column rendered that does not happen.
    assert grid.dashGridOptions["suppressColumnVirtualisation"] is True
    # The option rides beside the grid's own, and replaces none of them.
    assert grid.dashGridOptions["animateRows"] is False
    assert "getRowId" in grid.dashGridOptions


@pytest.mark.parametrize(
    ("page_module", "grid_id"),
    [
        (playlists, "playlists-overview-grid"),
        (playlist_scenarios, "playlist-scenarios-grid"),
    ],
    ids=["overview", "scenarios"],
)
def test_playlist_grids_draw_every_row_in_screen_order(page_module, grid_id):
    grid = _component_by_id(page_module.layout(), grid_id)

    # The browser's own text search finds only rows that are in the page. With
    # row virtualization on, the grid drew about 30 rows whatever the table's
    # length, so Ctrl+F missed every row beyond them.
    assert grid.dashGridOptions["suppressRowVirtualisation"] is True
    # With the cap left on, a table of 600 rows drew 501 and never the rest,
    # even when scrolled to its end.
    assert grid.dashGridOptions["suppressMaxRenderedRowRestriction"] is True
    # A sort must also reorder the page nodes: browser search and text
    # selection otherwise follow the old order, skipping rows on screen.
    assert grid.dashGridOptions["ensureDomOrder"] is True
    # The grid still scrolls inside itself, which keeps its header in view.
    assert "domLayout" not in grid.dashGridOptions


@pytest.mark.parametrize(
    "page_module", [playlists, playlist_scenarios], ids=["overview", "scenarios"]
)
def test_columns_menu_callback_fits_only_the_columns_it_showed(page_module):
    _checkboxes, (spec,) = _columns_menu_specs(page_module.COLUMNS_MENU_ID)
    source = next(
        script
        for script in GLOBAL_INLINE_SCRIPTS
        if spec["clientside_function"]["function_name"] in script
    )

    # One fit, of the columns this run showed. A wider fit on any later run
    # would undo a width the user set by hand.
    assert source.count("autoSizeColumns(") == 1
    assert "gridApi.autoSizeColumns(added, false)" in source
    # Nothing is fitted after a wait. A fit timed by frames or by a delay ran
    # before the headers existed in Firefox at some window widths, and clipped
    # sets that were whole without it.
    assert "requestAnimationFrame" not in source
    assert "setTimeout" not in source


# --- a benchmark with groups adds Category and Subcategory ahead of Scenario ---

TWO_LEVEL_CODE = "KovaaKsTwoLevelCode"
ONE_LEVEL_CODE = "KovaaKsOneLevelCode"


@pytest.fixture
def grouped_benchmarks(monkeypatch, benchmark_playlists):
    """Serve a two-level and a one-level benchmark beside the ungrouped tables."""
    ladder = [Rank(name="Iron", color="#ffffff", threshold=100)]
    for code in (TWO_LEVEL_CODE, ONE_LEVEL_CODE):
        data_service.playlist_database[code] = PlaylistData(
            name=code,
            code=code,
            scenarios=[
                Scenario(name="First", ranks=ladder),
                Scenario(name="Second", ranks=ladder),
            ],
        )
    groups_by_code = {
        TWO_LEVEL_CODE: (
            ScenarioGroup("Clicking", "#111111", 0, "Static", "#aaaaaa", 0),
            ScenarioGroup("Clicking", "#111111", 0, "Dynamic", "#bbbbbb", 1),
        ),
        ONE_LEVEL_CODE: (
            ScenarioGroup("Arm", "#111111", 0, "", None, 0),
            ScenarioGroup("Wrist", "#222222", 1, "", None, 1),
        ),
    }
    monkeypatch.setattr(playlist_scenarios, "get_scenario_groups", groups_by_code.get)


def _column_ids(page) -> list[str]:
    return [
        column.get("colId", column["field"])
        for column in _scenario_grid(page).columnDefs
    ]


def _group_columns(page) -> list[dict]:
    return [
        column
        for column in _scenario_grid(page).columnDefs
        if column.get("colId") in {"category", "subcategory"}
    ]


def test_playlist_scenarios_group_columns_follow_the_levels_a_benchmark_names(
    grouped_benchmarks,
):
    two_level = _column_ids(playlist_scenarios.layout(TWO_LEVEL_CODE))
    one_level = _column_ids(playlist_scenarios.layout(ONE_LEVEL_CODE))
    ungrouped_benchmark = _column_ids(playlist_scenarios.layout(BENCHMARK_CODE))
    plain = _column_ids(playlist_scenarios.layout(PLAIN_PLAYLIST_CODE))
    unknown = _column_ids(playlist_scenarios.layout("KovaaKsMissingCode"))

    # Ahead of Scenario, the category first.
    assert two_level[:3] == ["category", "subcategory", "scenario"]
    assert one_level[:2] == ["category", "scenario"]
    assert "subcategory" not in one_level
    # A table without groups is unchanged.
    assert two_level[2:] == ungrouped_benchmark
    for column_ids in (ungrouped_benchmark, plain, unknown):
        assert column_ids[0] == "scenario"
        assert not {"category", "subcategory"} & set(column_ids)


def test_playlist_scenarios_group_column_ids_are_the_one_way_choice():
    # A stored Columns menu choice is keyed by the ID, so renaming one resets
    # that choice in every browser. Changing this test is that decision.
    assert [column.column_id for column in playlist_scenarios.GROUP_COLUMNS] == [
        "category",
        "subcategory",
    ]


def test_playlist_scenarios_group_column_defs(grouped_benchmarks):
    category, subcategory = _group_columns(playlist_scenarios.layout(TWO_LEVEL_CODE))

    assert category == {
        "colId": "category",
        "headerName": "Category",
        "headerTooltip": "Category",
        "headerClass": "playlist-scenario-group-header",
        "field": "category_run",
        "spanRows": True,
        "getQuickFilterText": {"function": "params.data.category_name"},
        "tooltipValueGetter": {"function": "params.data.category_name || null"},
        "cellRenderer": "ScenarioGroupLabel",
        "cellRendererParams": {"nameField": "category_name"},
        "cellStyle": {"function": "scenarioGroupCellStyle(params.data.category_color)"},
        "cellClass": "playlist-scenario-group-cell",
        "pinned": "left",
        "lockPinned": True,
        "suppressMovable": True,
        "sortable": False,
        "resizable": False,
        "width": 34,
        "minWidth": 34,
        "maxWidth": 34,
        "suppressAutoSize": True,
    }
    assert subcategory == {
        key: (
            value.replace("category", "subcategory").replace("Category", "Subcategory")
            if isinstance(value, str)
            else {
                inner: text.replace("category", "subcategory")
                for inner, text in value.items()
            }
            if isinstance(value, dict)
            else value
        )
        for key, value in category.items()
    }


def test_playlist_scenarios_group_columns_merge_on_the_run_and_filter_on_the_name(
    grouped_benchmarks,
):
    for column in _group_columns(playlist_scenarios.layout(TWO_LEVEL_CODE)):
        level = column["colId"]
        # The grid merges neighboring cells with equal values, and two groups
        # can share a name across a category boundary.
        assert column["spanRows"] is True
        assert column["field"] == f"{level}_run"
        # The run is a number, so without this a typed digit would match it.
        assert column["getQuickFilterText"] == {"function": f"params.data.{level}_name"}


def test_playlist_scenarios_group_columns_are_fixed_pinned_and_never_sorted(
    grouped_benchmarks,
):
    page = playlist_scenarios.layout(TWO_LEVEL_CODE)

    for column in _group_columns(page):
        # Pinned so a tall group's label can follow the scroll.
        assert column["pinned"] == "left"
        assert column["width"] == column["minWidth"] == column["maxWidth"] == 34
        assert column["resizable"] is False
        assert column["sortable"] is False
        # Out of both auto-sizing passes: the grid's own, by its key list,
        # and the Columns menu's, which fits whatever it has just shown.
        assert column["suppressAutoSize"] is True
        assert column["colId"] not in playlist_scenarios.AUTO_SIZE_COLUMN_KEYS
        assert column["field"] not in playlist_scenarios.AUTO_SIZE_COLUMN_KEYS
        # No ``?sort=`` name, and never an opening sort.
        assert column["colId"] not in playlist_scenarios.SORT_URL_NAMES.values()
        assert column["field"] not in playlist_scenarios.SORT_URL_NAMES.values()
        assert "initialSort" not in column


def test_playlist_scenarios_scenario_cell_learns_the_levels_to_name(
    grouped_benchmarks,
):
    def scenario_params(code):
        columns = _scenario_grid(playlist_scenarios.layout(code)).columnDefs
        (scenario,) = [column for column in columns if column["field"] == "scenario"]
        return scenario.get("cellRendererParams")

    assert scenario_params(TWO_LEVEL_CODE) == {
        "groupLevels": [
            {"columnId": "category", "nameField": "category_name"},
            {"columnId": "subcategory", "nameField": "subcategory_name"},
        ]
    }
    assert scenario_params(ONE_LEVEL_CODE) == {
        "groupLevels": [{"columnId": "category", "nameField": "category_name"}]
    }
    assert scenario_params(BENCHMARK_CODE) is None
    assert scenario_params(PLAIN_PLAYLIST_CODE) is None
    # The module's shared definitions are never written to.
    assert "cellRendererParams" not in playlist_scenarios.TABLE_COLUMN_DEFS[0]


def test_playlist_scenarios_columns_menu_lists_the_group_levels_first(
    grouped_benchmarks,
):
    menu_id = playlist_scenarios.COLUMNS_MENU_ID
    two_level = playlist_scenarios.layout(TWO_LEVEL_CODE)
    one_level = playlist_scenarios.layout(ONE_LEVEL_CODE)
    ungrouped = _menu_entries(playlist_scenarios.layout(BENCHMARK_CODE), menu_id)

    # The Copy block's labels, which for one word are the headers' own.
    assert _menu_entries(two_level, menu_id) == [
        ("category", "Category"),
        ("subcategory", "Subcategory"),
        *ungrouped,
    ]
    assert _menu_entries(one_level, menu_id) == [("category", "Category"), *ungrouped]
    # A table without groups renders neither, so it leaves both stored
    # choices alone.
    for code in (BENCHMARK_CODE, PLAIN_PLAYLIST_CODE):
        entries = _menu_entries(playlist_scenarios.layout(code), menu_id)
        assert not {"category", "subcategory"} & {column for column, _ in entries}
    # Shown by default, matching the columns, which declare no ``initialHide``.
    for page in (two_level, one_level):
        checkboxes = {
            checkbox.id["column"]: checkbox
            for checkbox in _menu_checkboxes(page, menu_id)
        }
        for column in _group_columns(page):
            assert "initialHide" not in column
            assert "hide" not in column
            assert checkboxes[column["colId"]].checked is True
            assert checkboxes[column["colId"]].persistence is True


@pytest.mark.parametrize(
    ("sort", "grouped"),
    [
        (None, True),
        ("", True),
        ("last-played.desc", False),
        ("rank.asc,runs.desc", False),
        # Not a valid value, so the table opens unsorted, which is grouped.
        ("last-played.sideways", True),
        ("category.asc", True),
        (["runs.asc", "runs.desc"], True),
    ],
)
def test_playlist_scenarios_a_sort_in_the_address_opens_the_table_ungrouped(
    grouped_benchmarks, sort, grouped
):
    grid = _scenario_grid(playlist_scenarios.layout(TWO_LEVEL_CODE, sort=sort))

    assert grid.dashGridOptions["context"] == {"grouped": grouped}


def test_playlist_scenarios_cell_spanning_is_on_only_for_a_table_with_groups(
    grouped_benchmarks,
):
    for code in (TWO_LEVEL_CODE, ONE_LEVEL_CODE):
        options = _scenario_grid(playlist_scenarios.layout(code)).dashGridOptions
        assert options["enableCellSpan"] is True
        # Beside the Columns menu's option and the grid's own, replacing none.
        assert options["suppressColumnVirtualisation"] is True
        assert options["animateRows"] is False
        assert "getRowId" in options
        # Cell spanning rules these out on the same grid.
        assert "enableCellTextSelection" not in options
        assert "rowSelection" not in options
        assert "cellSelection" not in options
    for code in (BENCHMARK_CODE, PLAIN_PLAYLIST_CODE, "KovaaKsMissingCode"):
        options = _scenario_grid(playlist_scenarios.layout(code)).dashGridOptions
        assert "enableCellSpan" not in options
        assert "context" not in options


def test_playlist_scenarios_grouped_state_callback_reads_the_grid_and_redraws():
    spec = _column_state_spec("playlist-scenarios-group-sink")
    page = playlist_scenarios.layout("KovaaKsTestCode")
    store_outputs = {
        f"{component.id}.data"
        for component in _walk_components(page)
        if isinstance(component, dcc.Store)
    }

    assert spec["output"] in store_outputs
    # A sort and the filter box both set the state, so it listens to both.
    assert spec["inputs"] == [
        {"id": "playlist-scenarios-grid", "property": "columnState"},
        {"id": "playlist-scenarios-quick-filter", "property": "value"},
    ]
    assert spec["state"] == []
    source = next(
        script
        for script in GLOBAL_INLINE_SCRIPTS
        if spec["clientside_function"]["function_name"] in script
    )
    # The JavaScript reads the Python column IDs, never a hand-copied list.
    assert '["category", "subcategory"]' in source
    assert "GROUP_COLUMN_IDS" not in source
    # Filter text that is only spaces counts as empty.
    assert '(filterText || "").trim()' in source
    # The cells that read the state are the ones redrawn.
    assert 'columns: [...groupColumnIds, "scenario"]' in source
    # It only reads the column state. Writing that prop from Dash also sets
    # the column order.
    assert "applyColumnState" not in source
    assert "set_props" not in source


def test_playlist_scenarios_stale_merged_cells_are_rebuilt_after_each_model_update():
    # A workaround for AG Grid 35.3.1, which leaves merged cells stale after
    # two sort changes and then none. Remove it, and this test, when
    # dash-ag-grid bundles AG Grid 36.1.0 or later.
    spec = _column_state_spec("playlist-scenarios-group-sink")
    source = next(
        script
        for script in GLOBAL_INLINE_SCRIPTS
        if spec["clientside_function"]["function_name"] in script
    )

    # Only on a grid that merges cells, and once per grid, however often the
    # callback runs.
    assert 'if (gridApi.getGridOption("enableCellSpan"))' in source
    assert "repairedGrids.has(gridApi)" in source
    assert 'gridApi.addEventListener("modelUpdated"' in source
    # Hide, then show: the grid builds the cells again only for a column it
    # has just shown. Only the columns showing at that moment are touched, so
    # one the Columns menu has hidden stays hidden.
    hide = source.index("gridApi.setColumnsVisible(shown, false);")
    show = source.index("gridApi.setColumnsVisible(shown, true);")
    assert source.index("column.isVisible()") < hide < show
    assert source.count("setColumnsVisible(") == 2
