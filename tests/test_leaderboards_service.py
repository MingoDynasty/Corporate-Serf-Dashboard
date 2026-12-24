"""Test the leaderboard's fetch, its stored copy, and what each refuses."""

import json
import math
from datetime import UTC, datetime, timedelta
from http.client import BadStatusLine, UnknownProtocol

import pytest
import requests
from urllib3.exceptions import ProtocolError

from source.kovaaks import api_service
from source.kovaaks import leaderboards_service as service
from source.kovaaks.api_models import LeaderboardAPIResponse
from tests.leaderboards_app import COUNTRY, NAME, STEAM_ID, entry

SCENARIO, LEADERBOARD_ID = "Some scenario", 98_330


@pytest.fixture(autouse=True)
def cache(monkeypatch, tmp_path):
    """Give every case a cache of its own that knows one scenario's leaderboard."""
    monkeypatch.setattr(api_service, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(service, "_stored_requests", {})
    api_service.make_cache()
    api_service.save_leaderboard_id(SCENARIO, LEADERBOARD_ID, "total-play")
    return tmp_path / "cache" / "leaderboard" / "top_players" / "98330.json"


@pytest.fixture
def kovaaks(monkeypatch):
    """Answer the app's requests with whatever a test puts in the list."""
    answers = []

    class Response:
        status_code = 200

        def __init__(self, body):
            self.body = body

        def raise_for_status(self):
            pass

        def json(self):
            # As ``requests`` reads it, so 1e309 arrives as an infinity.
            return json.loads(self.body)

    def get(_url, **_kwargs):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return Response(answer if isinstance(answer, str) else json.dumps(answer))

    monkeypatch.setattr(api_service, "_session_get", get)
    return answers


def _response(count, total, entries=None):
    return {
        "page": 0,
        "max": 100,
        "total": total,
        "data": [entry(rank + 1) for rank in range(count)]
        if entries is None
        else entries,
    }


POSSIBLE = [(0, 0), (1, 1), (28, 28), (100, 40_381), (15, 28), (97, 1_000), (1, 1_000)]
IMPOSSIBLE = [
    (0, 28, "players_but_no_entries"),
    (1, 0, "more_entries_than_players"),
    (6, 5, "more_entries_than_players"),
    (101, 40_381, "too_many_entries"),
    (0, -5, "negative_player_count"),
]


@pytest.mark.parametrize(("count", "total"), POSSIBLE)
def test_counts_that_can_be_true_are_kept(cache, kovaaks, count, total):
    kovaaks.append(_response(count, total))
    fetched = service.fetch_leaderboard(SCENARIO)
    assert (len(fetched.entries), fetched.total_players) == (count, total)
    assert service.stored_leaderboard(SCENARIO) == fetched


@pytest.mark.parametrize(("count", "total", "reason"), IMPOSSIBLE)
def test_counts_that_cant_be_true_are_a_failed_fetch(
    cache, kovaaks, caplog, count, total, reason
):
    kovaaks.append(_response(count, total))
    assert service.fetch_leaderboard(SCENARIO) is None
    assert not cache.exists()
    assert reason in caplog.text


@pytest.mark.parametrize(("count", "total", "reason"), IMPOSSIBLE)
def test_a_stored_copy_passes_the_same_check(
    cache, kovaaks, caplog, count, total, reason
):
    kovaaks.append(_response(1, 1))
    service.fetch_leaderboard(SCENARIO)
    stored = json.loads(cache.read_text("utf-8"))
    stored |= {"total_players": total, "entries": stored["entries"] * count}
    cache.write_text(json.dumps(stored), encoding="utf-8")
    assert service.stored_leaderboard(SCENARIO) is None
    assert reason in caplog.text


def test_a_player_count_that_is_a_boolean_is_a_failed_fetch(cache, kovaaks, caplog):
    """Read as 1, it would pass for a leaderboard with one player."""
    kovaaks.append(_response(1, True))
    assert service.fetch_leaderboard(SCENARIO) is None
    assert not cache.exists()
    assert "total (boolean_not_number)" in caplog.text


@pytest.mark.parametrize("figure", ["position", "score", "accuracy_damage", "cm360"])
def test_a_copy_with_a_boolean_for_a_number_is_no_copy(cache, kovaaks, figure):
    kovaaks.append(_response(1, 1))
    service.fetch_leaderboard(SCENARIO)
    stored = json.loads(cache.read_text("utf-8"))
    for damaged in (
        stored | {"total_players": True},
        stored | {"entries": [stored["entries"][0] | {figure: True}]},
    ):
        cache.write_text(json.dumps(damaged), encoding="utf-8")
        assert service.stored_leaderboard(SCENARIO) is None


@pytest.mark.parametrize(
    "text",
    ["", '{"fetched_at"', "[]", "null", '{"total_players": 1, "entries": []}', "\0"],
)
def test_a_malformed_copy_is_no_copy(cache, text):
    cache.write_text(text, encoding="utf-8")
    assert service.stored_leaderboard(SCENARIO) is None


def test_a_missing_copy_is_no_copy_and_is_not_worth_a_log_line(caplog):
    assert service.stored_leaderboard(SCENARIO) is None
    assert service.stored_leaderboard("A scenario with no ID") is None
    assert caplog.text == ""


@pytest.mark.parametrize(
    "failure",
    [
        requests.ReadTimeout("slow"),
        requests.HTTPError("500 Server Error"),
        "not JSON",
        _response(3, 2),
        {"page": 0},
    ],
    ids=["timeout", "server error", "not JSON", "impossible", "wrong shape"],
)
def test_a_failed_fetch_leaves_the_stored_copy_untouched(cache, kovaaks, failure):
    kovaaks.append(_response(28, 28))
    service.fetch_leaderboard(SCENARIO)
    before = cache.read_bytes()
    if failure == "not JSON":
        failure = requests.exceptions.JSONDecodeError("Expecting value", "", 0)
    kovaaks.append(failure)
    assert service.fetch_leaderboard(SCENARIO) is None
    assert cache.read_bytes() == before


def test_a_copy_answers_a_pick_until_it_is_a_week_old():
    def aged(age):
        return service.Leaderboard(
            fetched_at=datetime.now(UTC) - age, total_players=0, entries=[]
        )

    assert service.is_fresh(aged(timedelta(0)))
    assert service.is_fresh(aged(timedelta(days=6, hours=23, minutes=59)))
    assert not service.is_fresh(aged(timedelta(days=7)))


def test_an_older_requests_answer_never_replaces_a_newer_ones(cache, monkeypatch):
    """The second request goes out, and is answered, while the first waits."""

    def answer_out_of_order(*_args, **_kwargs):
        monkeypatch.setattr(
            api_service,
            "get_leaderboard_scores",
            lambda *_args, **_kwargs: LeaderboardAPIResponse.model_validate(
                _response(2, 2)
            ),
        )
        assert service.fetch_leaderboard(SCENARIO).total_players == 2
        return LeaderboardAPIResponse.model_validate(_response(1, 1))

    monkeypatch.setattr(api_service, "get_leaderboard_scores", answer_out_of_order)
    # The later answer is what the earlier request returns, too.
    assert service.fetch_leaderboard(SCENARIO).total_players == 2
    assert service.stored_leaderboard(SCENARIO).total_players == 2


@pytest.mark.parametrize(
    ("raw", "known"),
    [
        (None, None),
        (0, None),
        (4.99, None),
        (5, 5),
        (250, 250),
        (-40, None),
        ("NaN", None),
        ("1e309", None),
        ("-1e309", None),
        (True, None),
        ('"52"', None),
        ("[52]", None),
    ],
)
def test_which_sensitivities_count(cache, kovaaks, raw, known):
    text = json.dumps(_response(1, 1, [entry(1, cm360="RAW")]))
    raw = raw if isinstance(raw, str) else json.dumps(raw)
    kovaaks.append(text.replace('"RAW"', raw))
    fetched = service.fetch_leaderboard(SCENARIO)
    assert fetched.entries[0].known_cm360 == known
    # And from the copy, which keeps what KovaaK's sent.
    assert service.stored_leaderboard(SCENARIO).entries[0].known_cm360 == known


@pytest.mark.parametrize(
    ("raw", "known"),
    [
        (None, None),
        (0, 0),
        (82_307, 82.307),
        (100_000, 100),
        (100_001, None),
        (-1, None),
        (77_300.5, 77.3005),
        ("NaN", None),
        ("1e309", None),
        (False, None),
        (True, None),
        ('"77300"', None),
        ("{}", None),
    ],
)
def test_which_accuracies_count(kovaaks, raw, known):
    text = json.dumps(_response(1, 1, [entry(1, accuracy="RAW")]))
    raw = raw if isinstance(raw, str) else json.dumps(raw)
    kovaaks.append(text.replace('"RAW"', raw))
    service.fetch_leaderboard(SCENARIO)
    assert service.stored_leaderboard(SCENARIO).entries[0].accuracy == known


def test_an_entry_with_no_attributes_has_neither_figure(kovaaks):
    kovaaks.append(_response(1, 1, [entry(1) | {"attributes": None}]))
    (only,) = service.fetch_leaderboard(SCENARIO).entries
    assert (only.accuracy, only.known_cm360) == (None, None)


def test_the_copy_holds_five_figures_and_no_player(cache, kovaaks):
    kovaaks.append(_response(2, 7))
    service.fetch_leaderboard(SCENARIO)
    stored = json.loads(cache.read_text("utf-8"))
    assert set(stored) == {"fetched_at", "total_players", "entries"}
    assert stored["entries"][0] == {
        "position": 1,
        "score": 1999.0,
        "accuracy_damage": 77_300.0,
        "cm360": 52.0,
    }


@pytest.mark.parametrize(
    ("damage", "named"),
    [
        ({"rank": NAME}, "data.*.rank (int_parsing)"),
        ({"score": NAME}, "data.*.score (float_parsing)"),
        ({"steamId": int(STEAM_ID)}, "data.*.steamId (string_type)"),
        ({"country": [COUNTRY]}, "data.*.country (string_type)"),
        ({"rank": True}, "data.*.rank (boolean_not_number)"),
        ({"score": False}, "data.*.score (boolean_not_number)"),
        ({"attributes": {"avgFps": NAME}}, "data.*.attributes.avgFps (float_parsing)"),
        ({"attributes": NAME}, "data.*.attributes (model_type)"),
        ({"score": math.inf}, "score (finite_number)"),
    ],
)
def test_a_response_the_app_cant_read_is_logged_by_field_and_reason(
    cache, kovaaks, caplog, damage, named
):
    """The error's own text quotes the entry, and an entry names a player."""
    caplog.set_level("DEBUG")
    kovaaks.append(_response(2, 2, [entry(rank) | damage for rank in (1, 2)]))
    assert service.fetch_leaderboard(SCENARIO) is None
    assert not cache.exists()
    (record,) = [each for each in caplog.records if each.name == service.__name__]
    # Once for the field, not once for each entry that has the fault.
    assert record.getMessage() == (
        f'Unusable leaderboard response for "{SCENARIO}" '
        f"(leaderboard {LEADERBOARD_ID}): {named}"
    )
    assert record.exc_info is None
    for private in (NAME, STEAM_ID, STEAM_ID[:10], COUNTRY):
        assert private not in caplog.text


def _refused_with(reason):
    response = requests.Response()
    response.status_code, response.reason = 503, reason
    response.url = "https://kovaaks.test/scores"
    return response


def test_a_failed_request_is_logged_without_the_servers_words(monkeypatch, caplog):
    """A reason phrase, or a status line that isn't one, can hold anything."""
    caplog.set_level("DEBUG")

    def broken_by(error):
        def get(_url, **_kwargs):
            raise requests.ConnectionError(ProtocolError("Connection aborted.", error))

        return get

    def redirected(_url, **_kwargs):
        response = _refused_with("Service Unavailable")
        response.history = [_refused_with("Found")]
        response.url = f"https://kovaaks.test/{NAME}"
        return response

    for get, logged in (
        (lambda _url, **_kwargs: _refused_with(NAME), "HTTP 503 for https://"),
        (redirected, "HTTP 503 for https://kovaaks.test/scores"),
        (broken_by(BadStatusLine(NAME)), "ConnectionError: BadStatusLine"),
        (broken_by(UnknownProtocol(NAME)), "ConnectionError: UnknownProtocol"),
    ):
        caplog.clear()
        monkeypatch.setattr(api_service, "_session_get", get)
        assert service.fetch_leaderboard(SCENARIO) is None
        assert logged in caplog.messages[-1]
        assert NAME not in caplog.text


def test_a_redirect_loop_is_logged_as_one(monkeypatch, caplog):
    """Its status alone would read as one redirect."""
    looped = requests.TooManyRedirects(
        "Exceeded 30 redirects.", response=_refused_with("Found")
    )
    looped.response.status_code = 302

    def loop(_url, **_kwargs):
        raise looped

    monkeypatch.setattr(api_service, "_session_get", loop)
    assert service.fetch_leaderboard(SCENARIO) is None
    assert "TooManyRedirects: HTTP 302 for https://" in caplog.messages[-1]


def test_the_list_holds_every_scenario_with_a_usable_id(cache):
    api_service.save_leaderboard_id("zeta", 1, "scenario-search")
    api_service.merge_seed_leaderboard_ids({"Alpha": 2, "beta": 3}, allow_removals=True)
    mapping_file = api_service._leaderboard_mapping_file()
    mapping = json.loads(mapping_file.read_text("utf-8"))
    mapping |= {"Broken": {"leaderboard_id": "x"}, "Odd": 7, "Empty": {}}
    mapping_file.write_text(json.dumps(mapping), encoding="utf-8")
    assert api_service.get_scenarios_with_leaderboards() == [
        "Alpha",
        "beta",
        SCENARIO,
        "zeta",
    ]
