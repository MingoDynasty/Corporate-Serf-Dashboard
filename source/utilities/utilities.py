"""
Utility functions for the Corporate Serf app.
"""

import math
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from source.kovaaks.data_models import RecordedSensitivity, RunData
    from source.kovaaks.play_sessions import TimeInRuns

# Abbreviated English month names, hardcoded so the absolute-timestamp format is
# locale-independent (``%b``/``calendar.month_abbr`` follow the process locale).
_MONTH_ABBREVIATIONS = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


def format_decimal(number: float | Decimal) -> Decimal | int:
    """
    Remove trailing zeroes from a float.
    Examples: 10.0 -> 10,  10.5 -> 10.5
    :param number: number to format.
    :return: formatted number.
    """
    decimal = Decimal(str(number))  # Convert to Decimal
    if decimal == decimal.to_integral():
        return int(decimal)
    return decimal.normalize()


def recorded_sensitivity_suffix(recorded: RecordedSensitivity | None) -> str:
    """Format an original game setting as a suffix, or return ``""``.

    ``format_decimal`` drops trailing zeroes without rounding: the recorded
    setting must not inherit cm/360's one-decimal grouping.
    """
    if recorded is None:
        return ""
    return (
        f" ({format_decimal(recorded.value)} {recorded.scale}"
        f" at {format_decimal(recorded.dpi)} DPI)"
    )


def sensitivity_text(run: RunData) -> str:
    """Write a run's sensitivity as the run list's Sensitivity column shows it.

    Such as ``45.0 cm/360``: the normalized value, so a converted run reads
    in cm/360 and ``recorded_sensitivity_suffix`` says what it was played at.
    """
    return f"{run.horizontal_sens} {run.sens_scale}"


def fov_text(run: RunData) -> str:
    """Write a run's FOV as the player typed it, then its scale if the file names one.

    A whole number drops its ``.0``, as the game's own setting reads.
    """
    if run.fov is None:
        return ""
    number = str(int(run.fov)) if run.fov.is_integer() else str(run.fov)
    return f"{number} {run.fov_scale}" if run.fov_scale else number


def format_approximate_duration(seconds: float) -> str:
    """Format a duration estimate without false precision.

    Examples: 45 -> "<1 min", 254 -> "5 min", 5940 -> "1 hr 39 min".
    Meant for estimates (ETAs), not measurements — precision below one
    minute is deliberately discarded.
    """
    if seconds < 60:
        return "<1 min"
    minutes = math.ceil(seconds / 60)
    if minutes < 60:
        return f"{minutes} min"
    hours, remainder = divmod(minutes, 60)
    if not remainder:
        return f"{hours} hr"
    return f"{hours} hr {remainder} min"


def format_absolute_timestamp(dt: datetime, *, include_seconds: bool = False) -> str:
    """
    Format a datetime as a humanized, GitHub-shaped absolute timestamp.

    Examples: ``Apr 9, 2026, 7:04 PM`` (default),
    ``Apr 9, 2026, 7:04:22 PM`` (``include_seconds=True``).

    The month is a hardcoded English abbreviation, the day and hour are
    unpadded, and minutes/seconds are zero-padded. The hour is 12-hour with
    ``0`` mapped to ``12`` so midnight is ``12:xx AM`` and noon ``12:xx PM``.
    Hand-rolled rather than ``strftime``-ed for locale independence (see the
    month array) and the unpadded hour (no cross-platform strftime code exists:
    ``%-I`` is POSIX-only, ``%#I`` Windows-only).

    The no-seconds variant is mirrored by ``dagfuncs.absoluteTime`` in
    ``assets/dashAgGridFunctions.js``; keep the two in sync by hand.

    :param dt: datetime to format (rendered in its own naive/local time).
    :param include_seconds: whether to append zero-padded seconds.
    :return: formatted timestamp string.
    """
    month = _MONTH_ABBREVIATIONS[dt.month - 1]
    meridiem = "AM" if dt.hour < 12 else "PM"
    hour = dt.hour % 12 or 12
    time_part = f"{hour}:{dt.minute:02d}"
    if include_seconds:
        time_part += f":{dt.second:02d}"
    return f"{month} {dt.day}, {dt.year}, {time_part} {meridiem}"


def format_short_date(day: date, today: date) -> str:
    """Format a date as ``Oct 12``, or ``Jan 1, 2027`` in another year than today's.

    For a date shown beside others of the same year, where the year on each
    would be noise. The month is the hardcoded English abbreviation and the
    day is unpadded, as in ``format_absolute_timestamp``.
    """
    short = f"{_MONTH_ABBREVIATIONS[day.month - 1]} {day.day}"
    if day.year == today.year:
        return short
    return f"{short}, {day.year}"


def format_time_of_day(dt: datetime) -> str:
    """Format a time of day as ``10:50 PM``, with no date and no seconds.

    The hour is 12-hour and unpadded, as in ``format_absolute_timestamp``.
    For a time shown under something that already gives its date.
    """
    meridiem = "AM" if dt.hour < 12 else "PM"
    return f"{dt.hour % 12 or 12}:{dt.minute:02d} {meridiem}"


def format_short_timestamp(dt: datetime, today: date) -> str:
    """Format a moment as ``Oct 4, 9:45 PM``, or ``Dec 30, 2025, 9:45 PM``.

    The absolute timestamp's shape with the year left out while it is
    today's year, which is ``format_short_date`` followed by the time of day.
    """
    return f"{format_short_date(dt.date(), today)}, {format_time_of_day(dt)}"


def format_score(value: float) -> str:
    """Format a score with thousands separators and at most two decimals.

    Trailing zeros are dropped: ``3324.0`` reads ``3,324`` and ``896.2``
    reads ``896.2``. Every table that shows a score formats it here, so one
    run never reads two ways on two pages.
    """
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def format_percent(fraction: float) -> str:
    """Format a fraction as a percentage to two decimals: 0.82307 -> "82.31%".

    Two decimals, as KovaaK's shows a run's accuracy in game, with trailing
    zeros kept so a right-aligned column lines up: 1.0 reads "100.00%". A
    half rounds up. Not ``round`` or a ``.2f`` format, which send a half to
    the even digit: 3.125% would read 3.12%.
    """
    # The inner round strips float noise that would land a half under its
    # rounding point: 57 / 800 * 10_000 is 712.4999999999999, which would read
    # 7.12% where the run's 7.125% rounds up to 7.13%.
    return f"{math.floor(round(fraction * 10_000, 6) + 0.5) / 100:.2f}%"


def format_elapsed_duration(seconds: float) -> str:
    """Format a measured length of time in the form the estimates use.

    Examples: 15 -> "<1 min", 45 -> "1 min", 599 -> "10 min", 3970 ->
    "1 hr 6 min". A measurement is rounded to the nearest minute, a half
    rounding up, where ``format_approximate_duration`` rounds an estimate up
    to the next one: a session of 1 hr 6 min 1 s reads "1 hr 6 min".

    Not the whole minutes gone by. A run's start is written to the
    millisecond and its end is the whole second in its stats file's name, so
    a run of 60 seconds measures a little under 60 and would read "<1 min".
    A time that rounds to zero reads "<1 min", which so means under 30
    seconds.
    """
    # Not ``round``, which sends a half to the even number: 2.5 minutes
    # would read 2 and 3.5 would read 4.
    minutes = math.floor(seconds / 60 + 0.5)
    if minutes < 1:
        return "<1 min"
    return _hours_and_minutes(minutes)


def _hours_and_minutes(minutes: int) -> str:
    """Write a whole number of minutes, one or more, as ``1 hr 6 min``."""
    hours, remainder = divmod(minutes, 60)
    if not hours:
        return f"{minutes} min"
    if not remainder:
        return f"{hours} hr"
    return f"{hours} hr {remainder} min"


def format_count(count: int, noun: str) -> str:
    """Word a count with its noun: ``1 run``, ``47 runs``, ``1,204 runs``."""
    return f"{count:,} {noun}" if count == 1 else f"{count:,} {noun}s"


def format_time_in_runs(total: TimeInRuns) -> str:
    """Word a time in runs with its run count, such as ``3 hr 8 min in 188 runs``.

    With a length for every run, the time is ``format_elapsed_duration``'s.
    With any run of no length it is a minimum: ``at least`` and the whole
    minutes gone by, because rounding 90 seconds up to 2 minutes would claim
    time nothing recorded. Under a minute recorded then reads ``unknown
    time``. The count always includes the runs with no length. No runs read
    as nothing at all.
    """
    if not total.run_count:
        return ""
    if total.is_unknown:
        time = "unknown time"
    elif total.without_length:
        time = f"at least {_hours_and_minutes(math.floor(total.seconds / 60))}"
    else:
        time = format_elapsed_duration(total.seconds)
    return f"{time} in {format_count(total.run_count, 'run')}"
