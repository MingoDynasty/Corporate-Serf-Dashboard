"""Fetch and store the first page of a scenario's global leaderboard.

What the Leaderboards page draws: how many players a leaderboard has, and the
position, score, accuracy and sensitivity of its first 100 entries. The
response also names each player. Nothing here keeps a name, a Steam ID or a
country, and nothing here logs one, a response the app can't read included.
"""

import itertools
import logging
import math
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Self

import requests
from pydantic import AwareDatetime, BaseModel, Field, ValidationError, model_validator
from pydantic_core import PydanticCustomError

from source.kovaaks import api_service
from source.kovaaks.api_models import (
    LeaderboardAPIResponse,
    Number,
    RankingPlayer,
    WholeNumber,
)
from source.kovaaks.request_logging import request_exception_summary

logger = logging.getLogger(__name__)

# The most entries one request returns.
MAX_ENTRIES = 100
STORED_COPY_MAX_AGE = timedelta(days=7)
# KovaaK's sends an accuracy as a percentage times this.
_ACCURACY_SCALE = 1000
# A lower one can't be real: 0.4 cm/360 at position 6 on one leaderboard. On
# 80 leaderboards sampled on 2026-12-23, 160 values were under 5 and only 19
# more under 8. There is no upper limit, since a real 250 can't be told from a
# wrong one.
MIN_CM360 = 5


class LeaderboardEntry(BaseModel):
    """One entry, with its figures as KovaaK's sent them.

    ``accuracy_damage`` and ``cm360`` can be missing or can't be true, so
    readers take ``accuracy`` and ``known_cm360``.
    """

    position: WholeNumber
    score: Number = Field(allow_inf_nan=False)
    accuracy_damage: Number | None
    cm360: Number | None

    @property
    def accuracy(self) -> float | None:
        """Return the hit accuracy in percent, or ``None`` when it is unknown."""
        if self.accuracy_damage is None:
            return None
        percent = self.accuracy_damage / _ACCURACY_SCALE
        return percent if 0 <= percent <= 100 else None

    @property
    def known_cm360(self) -> float | None:
        """Return the sensitivity in cm/360, or ``None`` when it is unknown."""
        if self.cm360 is None or not MIN_CM360 <= self.cm360 < math.inf:
            return None
        return self.cm360


class Leaderboard(BaseModel):
    """A leaderboard's size and its first entries, best first.

    Validation refuses counts that can't be true, so a response and a stored
    copy pass the same check. Fewer entries than there should be is allowed:
    ``entries`` is then what came.
    """

    fetched_at: AwareDatetime
    total_players: WholeNumber
    entries: list[LeaderboardEntry]

    @model_validator(mode="after")
    def _counts_can_be_true(self) -> Self:
        count = len(self.entries)
        # The reason is the error's type, because the type is all that is
        # logged of a validation error.
        if self.total_players < 0:
            raise PydanticCustomError("negative_player_count", "")
        if count > MAX_ENTRIES:
            raise PydanticCustomError("too_many_entries", "")
        if count > self.total_players:
            raise PydanticCustomError("more_entries_than_players", "")
        if not count and self.total_players:
            raise PydanticCustomError("players_but_no_entries", "")
        return self


# Two requests for one leaderboard can be answered out of order. Each takes a
# number as it goes out, and an answer is stored only over an older request's.
# Not the clock, which can be set back and would then refuse every later answer.
_store_lock = threading.Lock()
_request_numbers = itertools.count(1)
_stored_requests: dict[int, int] = {}


def _leaderboard_cache_file(leaderboard_id: int) -> Path:
    return Path(
        api_service.CACHE_DIR, "leaderboard", "top_players", f"{leaderboard_id}.json"
    )


def _faults(error: ValidationError) -> str:
    """Name the fields that didn't validate and why, with no value from them.

    The error's own text quotes the input, which can be a player's name or
    part of a Steam ID. The field names are the models' own: none of them holds
    a mapping, whose keys would come from the input. A list index is written
    ``*``, so a fault that every entry has is named once.
    """
    faults = [
        ".".join("*" if isinstance(part, int) else part for part in fault["loc"])
        + f" ({fault['type']})"
        for fault in error.errors(include_url=False, include_input=False)
    ]
    return ", ".join(dict.fromkeys(fault.strip() for fault in faults))


def stored_leaderboard(scenario_name: str) -> Leaderboard | None:
    """Return a scenario's stored leaderboard, however old, or ``None``.

    A copy that is missing, malformed, or whose counts can't be true is none.
    """
    leaderboard_id = api_service.get_cached_leaderboard_id(scenario_name)
    if leaderboard_id is None:
        return None
    return _read_stored(leaderboard_id)


def _read_stored(leaderboard_id: int) -> Leaderboard | None:
    cache_file = _leaderboard_cache_file(leaderboard_id)
    if not cache_file.exists():
        return None
    data = api_service._read_json(cache_file)
    if data is None:
        return None
    try:
        return Leaderboard.model_validate(data)
    except ValidationError as error:
        logger.warning(
            'Ignoring the stored leaderboard "%s": %s', cache_file, _faults(error)
        )
        return None


def is_fresh(leaderboard: Leaderboard) -> bool:
    """Return whether a stored leaderboard is recent enough to answer a pick."""
    return datetime.now(UTC) - leaderboard.fetched_at < STORED_COPY_MAX_AGE


def fetch_leaderboard(scenario_name: str) -> Leaderboard | None:
    """Fetch a scenario's leaderboard and store it, or return ``None``.

    A failure is logged and leaves the stored copy as it was. When a later
    request's answer is already stored, that one is returned.
    """
    leaderboard_id = api_service.get_cached_leaderboard_id(scenario_name)
    if leaderboard_id is None:
        logger.warning('No leaderboard ID is known for "%s"', scenario_name)
        return None
    request_number = next(_request_numbers)
    try:
        response = api_service.get_leaderboard_scores(
            leaderboard_id, max_results=MAX_ENTRIES
        )
        fetched = _from_response(response)
    except requests.RequestException as error:
        logger.warning(
            'Failed to fetch the leaderboard of "%s" (leaderboard %s): %s',
            scenario_name,
            leaderboard_id,
            request_exception_summary(error),
        )
        return None
    except ValidationError as error:
        logger.warning(
            'Unusable leaderboard response for "%s" (leaderboard %s): %s',
            scenario_name,
            leaderboard_id,
            _faults(error),
        )
        return None
    return _store(leaderboard_id, request_number, fetched)


def _from_response(response: LeaderboardAPIResponse) -> Leaderboard:
    return Leaderboard(
        fetched_at=datetime.now(UTC),
        total_players=response.total,
        entries=[_entry(player) for player in response.data],
    )


def _entry(player: RankingPlayer) -> LeaderboardEntry:
    attributes = player.attributes
    return LeaderboardEntry(
        position=player.rank,
        score=player.score,
        accuracy_damage=attributes.accuracyDamage if attributes else None,
        cm360=attributes.cm360 if attributes else None,
    )


def _store(
    leaderboard_id: int, request_number: int, fetched: Leaderboard
) -> Leaderboard:
    with _store_lock:
        if _stored_requests.get(leaderboard_id, 0) > request_number:
            return _read_stored(leaderboard_id) or fetched
        api_service._write_json(
            _leaderboard_cache_file(leaderboard_id), fetched.model_dump(mode="json")
        )
        _stored_requests[leaderboard_id] = request_number
        return fetched
