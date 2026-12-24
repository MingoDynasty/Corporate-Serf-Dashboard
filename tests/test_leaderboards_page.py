"""Test what the Leaderboards page says, and what each action may do."""

from datetime import UTC, datetime, timedelta

import dash
import pytest

from source.kovaaks.leaderboards_service import Leaderboard, LeaderboardEntry
from tests.rendered_text import rendered_text

# Importing a page registers it, which needs an app with pages. The conftest's
# config is in place by then.
_app = dash.Dash(__name__, use_pages=True, pages_folder="")

from source.pages import leaderboards as page  # noqa: E402

SCENARIO = "Some scenario"


def _board(count, total, *, age=timedelta(0), accuracy=77_300.0, cm360=52.0):
    return Leaderboard(
        fetched_at=datetime.now(UTC) - age,
        total_players=total,
        entries=[
            LeaderboardEntry(
                position=rank + 1,
                score=1_048.8 - rank,
                accuracy_damage=accuracy,
                cm360=cm360,
            )
            for rank in range(count)
        ],
    )


@pytest.fixture
def world(monkeypatch):
    """Stand in for the stored copy and KovaaK's, and record what is asked."""

    class World:
        stored = None
        fetched = None
        asked = ()

    world = World()

    def ask(what, answer):
        def record(*_args):
            world.asked = (*world.asked, what)
            return answer()

        return record

    monkeypatch.setattr(page, "stored_leaderboard", ask("copy", lambda: world.stored))
    monkeypatch.setattr(
        page, "fetch_leaderboard", ask("KovaaK's", lambda: world.fetched)
    )
    monkeypatch.setattr(
        page, "record_interactive_activity", ask("activity", lambda: None)
    )
    return world


def _act(kind, scenario=SCENARIO, channels=None):
    answer, send, hide, _registry = page.answer_action(
        {"scenario": scenario, "number": 3, "kind": kind}, channels or {}
    )
    return answer, send, hide


OLD = timedelta(days=8)


def test_an_open_reads_the_copy_whatever_its_age_and_asks_for_nothing(world):
    world.stored = _board(100, 40_381, age=OLD)
    answer, send, _hide = _act("open")
    assert world.asked == ("copy",)
    assert answer["charts"]
    assert not answer["from_cache"]
    assert send is dash.no_update


@pytest.mark.parametrize(
    ("kind", "stored", "asked"),
    [
        ("pick", _board(1, 1), ("activity", "copy")),
        ("pick", _board(1, 1, age=OLD), ("activity", "copy", "KovaaK's")),
        ("pick", None, ("activity", "copy", "KovaaK's")),
        ("refresh", _board(1, 1), ("activity", "KovaaK's")),
    ],
    ids=["pick, fresh", "pick, old", "pick, no copy", "refresh"],
)
def test_what_a_pick_and_a_refresh_ask_for(world, kind, stored, asked):
    """Either counts as activity, so the percentile worker makes way."""
    world.stored, world.fetched = stored, _board(2, 2)
    _act(kind)
    assert world.asked == asked


def test_a_clear_asks_for_nothing(world):
    answer, send, _hide = _act("clear", scenario=None)
    assert world.asked == ()
    assert rendered_text(answer["message"]) == (
        "Select a scenario to load its leaderboard from KovaaK's."
    )
    assert send is dash.no_update


def test_a_call_with_no_action_does_nothing(world):
    assert page.answer_action(None, {}) == (dash.no_update,) * 4
    assert world.asked == ()


@pytest.mark.parametrize("kind", ["pick", "refresh"])
def test_a_failed_fetch_draws_the_copy_and_marks_it(world, kind):
    world.stored = _board(100, 1_234, age=OLD)
    answer, send, _hide = _act(kind)
    assert answer["charts"]
    assert answer["from_cache"]
    if kind == "pick":
        assert send == []
        return
    (toast,) = send
    assert (toast["color"], toast["title"], toast["message"]) == (
        "yellow",
        "Refresh failed · data from cache",
        "Couldn't refresh. The leaderboard shown is from cache.",
    )


@pytest.mark.parametrize("kind", ["pick", "refresh"])
def test_a_failed_fetch_with_no_copy_says_so_in_place(world, kind):
    answer, send, _hide = _act(kind)
    assert rendered_text(answer["message"]) == (
        "Couldn't load this leaderboard. Click **Refresh** to try again."
    )
    assert answer["players"] is None
    if kind == "refresh":
        (toast,) = send
        assert (toast["color"], toast["title"], toast["message"]) == (
            "red",
            "Leaderboard refresh failed",
            "Couldn't load this leaderboard.",
        )


@pytest.mark.parametrize("kind", ["pick", "refresh"])
def test_the_failure_toast_comes_down_with_a_pick_or_a_good_refresh(world, kind):
    world.fetched = _board(1, 1)
    channels = {"leaderboards-refresh-problem": "on screen"}
    _answer, send, hide = _act(kind, channels=channels)
    assert (send, hide) == ([], ["on screen"])


def test_an_unexpected_error_is_a_failed_load_and_not_an_endless_one(
    world, monkeypatch, caplog
):
    def cant_write(_scenario):
        raise PermissionError("The cache file is locked")

    monkeypatch.setattr(page, "fetch_leaderboard", cant_write)
    answer, send, _hide = _act("refresh")
    assert answer["number"] == 3
    assert rendered_text(answer["message"]).startswith(
        "Couldn't load this leaderboard."
    )
    assert send[0]["color"] == "red"
    assert 'Failed to show the leaderboard of "Some scenario"' in caplog.text


@pytest.mark.parametrize(
    ("count", "total", "text"),
    [
        (0, 0, "0 players"),
        (1, 1, "1 player"),
        (28, 28, "All 28 players"),
        (100, 100, "All 100 players"),
        (100, 40_381, "Top 100 of 40,381 players"),
        (15, 28, "Top 15 of 28 players"),
        (97, 1_000, "Top 97 of 1,000 players"),
        (1, 1_000, "Top 1 of 1,000 players"),
    ],
)
def test_the_line_counts_the_entries_that_came(count, total, text):
    assert page.players_text(_board(count, total)) == text


def test_the_messages_with_no_charts(world):
    answer, *_ = _act("open")
    assert rendered_text(answer["message"]) == (
        "This leaderboard isn't loaded yet. Click **Refresh** to load it."
    )
    assert answer["players"] is None
    world.stored = _board(0, 0)
    answer, *_ = _act("open")
    assert rendered_text(answer["message"]) == "This leaderboard has no scores yet."
    assert answer["players"] == "0 players"
    assert answer["charts"] is None


def test_the_charts_and_the_table_agree_on_what_is_unknown():
    board = _board(3, 3)
    board.entries[0].cm360 = 4.99
    board.entries[1].accuracy_damage = 100_001
    answer = page.build_answer(
        {"scenario": SCENARIO, "number": 1, "kind": "open"}, board, failed=False
    )
    charts = answer["charts"]
    assert charts["accuracy"]["description"] == "Accuracy, known for 2 of 3 players."
    assert charts["sensitivity"]["description"] == (
        "Sensitivity, known for 2 of 3 players."
    )
    rows = charts["rows"]
    assert [row["cm360_display"] for row in rows] == ["N/A", "52.0", "52.0"]
    assert [row["accuracy_display"] for row in rows] == ["77.30%", "N/A", "77.30%"]
    # ``None`` is what the grid's comparator sorts last in both directions.
    assert (rows[0]["cm360"], rows[1]["accuracy"]) == (None, None)
    assert (rows[0]["position_display"], rows[0]["score_display"]) == ("1", "1,048.8")


def _components(root):
    yield root
    children = getattr(root, "children", None)
    for child in children if isinstance(children, (list, tuple)) else [children]:
        if child is not None and not isinstance(child, str):
            yield from _components(child)


def test_the_dropdown_cant_pick_or_remember_by_itself(monkeypatch):
    monkeypatch.setattr(page, "get_scenarios_with_leaderboards", lambda: [SCENARIO])
    (dropdown,) = [
        each
        for each in _components(page.layout())
        if getattr(each, "id", None) == page.SCENARIO_ID
    ]
    props = dropdown.to_plotly_json()["props"]
    assert "persistence" not in props
    assert "autoSelectOnBlur" not in props
    assert props["data"] == [SCENARIO]
    assert props["placeholder"] == "Scenario name"
    assert props["nothingFoundMessage"] == (
        "No scenario found. The list holds the scenarios whose leaderboard the app"
        " knows."
    )


def test_the_table_names_its_columns_and_no_player():
    (table,) = [
        each
        for each in _components(page.layout())
        if getattr(each, "id", None) == page.TABLE_ID
    ]
    assert [column["headerName"] for column in table.columnDefs] == [
        "Position",
        "Score",
        "Accuracy",
        "cm/360",
    ]
