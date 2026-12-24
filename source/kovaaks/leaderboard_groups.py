"""PROTOTYPE: fetch and cut a leaderboard into the groups being compared.

Every group is the first entries of one list, so one stored copy answers for
any group no larger than itself. KovaaK's refuses more than 100 entries in one
request, so a larger group is fetched in pages, four at a time.
"""

import logging
import math
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

import requests
from pydantic import AwareDatetime, BaseModel, ValidationError

from source.kovaaks import api_service, data_service
from source.kovaaks.api_models import LeaderboardAPIResponse
from source.kovaaks.leaderboards_service import (
    MAX_ENTRIES as PAGE_SIZE,
)
from source.kovaaks.leaderboards_service import (
    STORED_COPY_MAX_AGE,
    LeaderboardEntry,
    _entry,
    _faults,
)
from source.kovaaks.playlist_visibility_service import get_shown_playlist_codes
from source.kovaaks.request_logging import request_exception_summary

logger = logging.getLogger(__name__)

# Keeps a click under 31 requests. The top 1% of the largest leaderboard is
# 8,523 players.
MAX_FETCHED = 3000
AT_ONCE = 4

COUNTS = {"100": 100, "500": 500, "1000": 1000}
ONE_PERCENT = "1%"
TOP_RANK = "rank"
COMPARE = "compare"
GROUP_LABELS = {
    "100": "Top 100",
    "500": "Top 500",
    "1000": "Top 1,000",
    ONE_PERCENT: "Top 1%",
    TOP_RANK: "Top rank",
}

# Kept between requests, so that its threads keep their connections.
_pool = ThreadPoolExecutor(AT_ONCE, thread_name_prefix="leaderboard-page")


class TopRank(NamedTuple):
    """The highest-scoring top rank among a scenario's benchmarks.

    The benchmarks counted are those shown on the Playlists page, or every one
    when none of the scenario's is shown (``shown`` is then ``False``).
    """

    name: str
    threshold: float
    benchmark: str
    benchmark_count: int
    shown: bool


class Cost(NamedTuple):
    """What a fetch took."""

    requests: int
    seconds: float


class StoredBoard(BaseModel):
    """A leaderboard's size and as many of its first entries as were fetched."""

    fetched_at: AwareDatetime
    total_players: int
    entries: list[LeaderboardEntry]

    @property
    def reaches_the_end(self) -> bool:
        """Return whether there is nothing further to fetch."""
        return len(self.entries) >= min(self.total_players, MAX_FETCHED)


class Group(NamedTuple):
    """One group cut from a stored copy. ``cut_short`` is by ``MAX_FETCHED``."""

    key: str
    entries: list[LeaderboardEntry]
    total_players: int
    fetched_at: datetime
    cut_short: bool


def top_rank(scenario: str) -> TopRank | None:
    """Return a scenario's top rank, or ``None`` when it is in no benchmark."""
    found = [
        (item.ranks[-1], playlist)
        for playlist in list(data_service.playlist_database.values())
        for item in playlist.scenarios
        if item.name == scenario and item.ranks
    ]
    if not found:
        return None
    codes = get_shown_playlist_codes()
    shown = [one for one in found if one[1].code in codes]
    rank, benchmark = max(shown or found, key=lambda one: one[0].threshold)
    return TopRank(
        rank.name,
        rank.threshold,
        benchmark.name,
        len(shown or found),
        bool(shown),
    )


def _size(key: str, total_players: int) -> int:
    """Return how many players a group of a counted size has."""
    if key == ONE_PERCENT:
        return math.ceil(total_players / 100)
    return min(COUNTS[key], total_players)


def _covers(board: StoredBoard, key: str, rank: TopRank | None) -> bool:
    if board.reaches_the_end:
        return True
    if key == COMPARE:
        return all(_covers(board, one, rank) for one in GROUP_LABELS)
    if key == TOP_RANK:
        return rank is None or board.entries[-1].score < rank.threshold
    return len(board.entries) >= _size(key, board.total_players)


def cut(board: StoredBoard, key: str, rank: TopRank | None) -> Group:
    """Cut one group from a stored copy that covers it."""
    if key == TOP_RANK:
        threshold = math.inf if rank is None else rank.threshold
        entries = [entry for entry in board.entries if entry.score >= threshold]
        cut_short = (
            len(entries) == len(board.entries)
            and len(entries) < board.total_players
            and rank is not None
        )
    else:
        size = _size(key, board.total_players)
        entries = board.entries[:size]
        cut_short = len(entries) < size
    return Group(key, entries, board.total_players, board.fetched_at, cut_short)


def _file(leaderboard_id: int) -> Path:
    # Not the app's own folder, whose files hold at most 100 entries.
    return Path(
        api_service.CACHE_DIR,
        "leaderboard",
        "top_players_prototype",
        f"{leaderboard_id}.json",
    )


def stored_board(scenario: str, key: str, rank: TopRank | None) -> StoredBoard | None:
    """Return the stored copy when it covers a group, however old it is."""
    leaderboard_id = api_service.get_cached_leaderboard_id(scenario)
    if leaderboard_id is None or not _file(leaderboard_id).exists():
        return None
    try:
        board = StoredBoard.model_validate(
            api_service._read_json(_file(leaderboard_id))
        )
    except ValidationError as error:
        logger.warning("Ignoring a stored prototype leaderboard: %s", _faults(error))
        return None
    return board if _covers(board, key, rank) else None


def is_fresh(board: StoredBoard) -> bool:
    """Return whether a stored copy is recent enough to answer a pick."""
    return datetime.now(UTC) - board.fetched_at < STORED_COPY_MAX_AGE


def fetch_board(
    scenario: str, key: str, rank: TopRank | None
) -> tuple[StoredBoard, Cost] | None:
    """Fetch enough pages for a group and store them, or return ``None``."""
    leaderboard_id = api_service.get_cached_leaderboard_id(scenario)
    if leaderboard_id is None:
        return None
    started = time.perf_counter()

    def page(number: int) -> LeaderboardAPIResponse:
        return api_service.get_leaderboard_scores(
            leaderboard_id, page=number, max_results=PAGE_SIZE
        )

    try:
        first = page(0)
        board = StoredBoard(
            fetched_at=datetime.now(UTC),
            total_players=first.total,
            entries=[_entry(player) for player in first.data],
        )
        pages = 1
        while board.entries and not _covers(board, key, rank):
            # How far a counted group goes is known. A top rank's end is found
            # by reading on, a round at a time.
            counted = [
                _size(one, board.total_players)
                for one in ((*COUNTS, ONE_PERCENT) if key == COMPARE else (key,))
                if one != TOP_RANK
            ]
            wanted = math.ceil(min(max(counted, default=0), MAX_FETCHED) / PAGE_SIZE)
            last = min(
                max(wanted, pages + AT_ONCE if wanted <= pages else 0),
                math.ceil(min(board.total_players, MAX_FETCHED) / PAGE_SIZE),
            )
            answers = list(_pool.map(page, range(pages, last)))
            pages = last
            # A player who moves up between two pages would come twice.
            seen = {entry.position for entry in board.entries}
            came = [_entry(player) for answer in answers for player in answer.data]
            new = [entry for entry in came if entry.position not in seen]
            if not new:
                break
            board.entries.extend(new)
    except requests.RequestException as error:
        logger.warning(
            'Failed to fetch the leaderboard of "%s" (leaderboard %s): %s',
            scenario,
            leaderboard_id,
            request_exception_summary(error),
        )
        return None
    except ValidationError as error:
        logger.warning(
            'Unusable leaderboard response for "%s" (leaderboard %s): %s',
            scenario,
            leaderboard_id,
            _faults(error),
        )
        return None
    api_service._write_json(_file(leaderboard_id), board.model_dump(mode="json"))
    return board, Cost(pages, time.perf_counter() - started)


def requests_for(group: Group) -> int:
    """Return how many requests a group takes when it is fetched alone."""
    size = len(group.entries)
    if group.key == TOP_RANK:
        # Its end is known once a player below it has come.
        size = min(size + 1, group.total_players, MAX_FETCHED)
    return max(1, math.ceil(size / PAGE_SIZE))
