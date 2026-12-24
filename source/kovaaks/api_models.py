"""
Pydantic models for Kovaak's API responses.
"""

import datetime
from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, Field, field_validator
from pydantic_core import PydanticCustomError


def _refuse_boolean(value: Any) -> Any:
    if isinstance(value, bool):
        raise PydanticCustomError("boolean_not_number", "Input should be a number")
    return value


# Pydantic reads a JSON true or false as 1 or 0, which passes for a real count
# or score.
WholeNumber = Annotated[int, BeforeValidator(_refuse_boolean)]
Number = Annotated[float, BeforeValidator(_refuse_boolean)]


class Scenario(BaseModel):
    """Represent a scenario included in a playlist response."""

    author: str
    aimType: str
    playCount: int
    scenarioName: str
    webappUsername: str
    steamAccountName: str


class Playlist(BaseModel):
    """Represent a playlist returned by KovaaK's."""

    playlistName: str
    subscribers: int
    scenarioList: list[Scenario]
    playlistCode: str
    playlistId: int
    published: datetime.datetime
    steamId: int
    steamAccountName: str
    webappUsername: str
    description: str
    aimType: str
    playlistDuration: int


class PlaylistAPIResponse(BaseModel):
    """Represent a paginated playlist response."""

    page: int
    max: int
    total: int
    data: list[Playlist]

    @field_validator("data", mode="before")
    @classmethod
    def ignore_null_playlist_items(cls, value: object) -> object:
        """Discard null playlist entries before response validation."""
        if isinstance(value, list):
            return [item for item in value if item is not None]
        return value


class EvxlPlaylistScenario(BaseModel):
    """Represent one scenario in an Evxl playlist-by-code response."""

    scenario_name: str


class EvxlPlaylist(BaseModel):
    """Represent the playlist payload in an Evxl playlist-by-code response.

    Evxl returns snake_case fields and several extras (``is_private``,
    ``author_name``, ...) the app does not need; pydantic ignores them.
    """

    playlist_name: str
    playlist_code: str
    scenario_list: list[EvxlPlaylistScenario]


class EvxlPlaylistByCodeResponse(BaseModel):
    """Represent Evxl's exact-sharecode playlist lookup response."""

    playlist: EvxlPlaylist


class BenchmarkScenario(BaseModel):
    """Represent one scenario's progress in a benchmark."""

    score: int
    leaderboard_rank: None
    scenario_rank: int
    rank_maxes: list[float]
    leaderboard_id: int


class Category(BaseModel):
    """Represent a benchmark category and its scenario progress."""

    benchmark_progress: int
    category_rank: int
    rank_maxes: list[float]
    scenarios: dict[str, BenchmarkScenario]


class Rank(BaseModel):
    """Represent a benchmark rank and its display assets."""

    icon: str
    name: str
    # KovaaK's omits `color` on some rank tiers; the importer sources served
    # rank colors from Evxl, not this field, so a missing value is harmless.
    color: str | None = None
    frame: str
    description: str
    playercard_large: str
    playercard_small: str


class BenchmarksAPIResponse(BaseModel):
    """Represent a player's benchmark progress response."""

    # KovaaK's sends a fractional value here on some benchmarks (e.g. 74452.55);
    # ``int`` would reject the whole response, and nothing reads this field.
    benchmark_progress: float
    overall_rank: int
    categories: dict[str, Category]
    ranks: list[Rank]


class Attributes(BaseModel):
    """Represent optional run attributes attached to a leaderboard score."""

    # fov: int
    hash: str | None = None
    cm360: float | None = None
    epoch: int | None = None
    # kills: int
    score: float | None = None
    avgFps: float | None = None
    avgTtk: float | None = None
    fovScale: str | None = None
    vertSens: float | None = None
    horizSens: float | None = None
    resolution: str | None = None
    sensScale: str | None = None
    pauseCount: int | None = None
    pauseDuration: int | None = None
    # Whole on every entry seen, and documented nowhere. An ``int`` would refuse
    # the whole response over one fraction, and with it the player's position.
    accuracyDamage: float | None = None
    challengeStart: str | None = None
    # modelOverrides: ModelOverrides
    # sensRandomizer: None
    scenarioVersion: str | None = None
    # clientBuildVersion: str

    @field_validator("accuracyDamage", "cm360", mode="before")
    @classmethod
    def _unknown_unless_a_number(cls, value: Any) -> int | float | None:
        """Read anything but a JSON number as unknown.

        One odd figure then costs only itself, not every entry beside it.
        """
        return value if type(value) in (int, float) else None


class RankingPlayer(BaseModel):
    """Represent one player entry on a scenario leaderboard."""

    steamId: str
    score: Number
    rank: WholeNumber
    steamAccountName: str | None = None
    webappUsername: str | None = None
    kovaaksPlusActive: bool | None = None
    country: str | None = None
    attributes: Attributes | None = None


class LeaderboardAPIResponse(BaseModel):
    """Represent a paginated scenario leaderboard response."""

    page: int
    max: int
    total: WholeNumber
    data: list[RankingPlayer]


class UserScenarioCounts(BaseModel):
    """Represent a user's play count for one scenario."""

    plays: int


class UserScenarioTotalPlayItem(BaseModel):
    """Represent one scenario in a user's total-play response."""

    leaderboardId: str
    scenarioName: str
    counts: UserScenarioCounts
    rank: int | None = None
    score: float | None = None


class UserScenarioTotalPlayAPIResponse(BaseModel):
    """Represent a paginated user total-play response."""

    page: int
    max: int
    total: int
    data: list[UserScenarioTotalPlayItem]


class ScenarioSearchCounts(BaseModel):
    """Represent aggregate counts for a scenario search result."""

    plays: int | None = None
    entries: int | None = None


class ScenarioSearchDetails(BaseModel):
    """Represent descriptive details for a scenario search result."""

    aimType: str | None = None
    authors: list[str] | None = None
    description: str | None = None


class ScenarioSearchTopScore(BaseModel):
    """Represent the top score attached to a scenario search result."""

    score: float | None = None


class ScenarioSearchItem(BaseModel):
    """Represent one scenario returned by exact-name search."""

    rank: int
    leaderboardId: int
    scenarioName: str
    scenario: ScenarioSearchDetails | None = None
    counts: ScenarioSearchCounts | None = None
    topScore: ScenarioSearchTopScore | None = None


class ScenarioSearchAPIResponse(BaseModel):
    """Represent a paginated scenario search response."""

    page: int
    max: int
    total: int
    data: list[ScenarioSearchItem]


class ScenarioRankStatus(StrEnum):
    """Describe whether current scenario rank data is available."""

    RANKED = "RANKED"
    UNRANKED = "UNRANKED"
    UNKNOWN = "UNKNOWN"


class ScenarioRankInfo(BaseModel):
    """Represent current rank information for a selected scenario."""

    status: ScenarioRankStatus
    rank: int | None = None
    leaderboard_id: int | None = None
    scenario_name: str | None = None
    score: float | None = None
    matched_steam_id: str | None = None
    total_players: int | None = None
    percentile: float | None = None
    fetched_at: datetime.datetime | None = None
    error_message: str | None = None
    warning_message: str | None = Field(default=None, exclude=True)
    # Transient structural marker for the stale-rank fallback. That path is
    # read-only, and every normal cache write drops the default None via
    # exclude_none, so this never becomes persisted rank data.
    served_stale: bool | None = None
    # Transient marker: the leaderboard total could not be re-read, so the
    # total and percentile beside the position are the last cached ones, or
    # absent when nothing was cached. ``exclude`` rather than the
    # ``exclude_none`` reliance ``served_stale`` uses, because totals are
    # stripped before a rank write while this marker would survive it, and
    # ``_cached_rank`` does not clear it -- a stuck True would outlive the
    # failure it describes.
    total_refresh_failed: bool | None = Field(default=None, exclude=True)
