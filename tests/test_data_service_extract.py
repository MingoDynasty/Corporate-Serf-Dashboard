import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from sortedcontainers import SortedList

from source.kovaaks import data_service
from source.kovaaks.data_models import RecordedSensitivity, RunData, ScenarioStats
from source.kovaaks.play_sessions import (
    PLAY_SESSION_BREAK_LIMIT,
    split_into_play_sessions,
)
from source.kovaaks.typical_score import build_typical_scores, format_typical_score
from source.my_watchdog import file_watchdog

extract_data_from_file = data_service.extract_data_from_file

SCENARIO_NAME = "1w4ts"

SUB_CSV_HEADER = (
    "Weapon,Shots,Hits,Damage Done,Damage Possible,,Sens Scale,Horiz Sens,Vert Sens,"
    "FOV,Hide Gun,Crosshair,Crosshair Scale,Crosshair Color,ADS Sens,ADS Zoom Scale,"
    "Avg Target Scale,Avg Time Dilation"
)


DAMAGE_SUB_CSV_ROW = "Rifle,100,50,75,100,,Overwatch,2.3456,0,0,0,0,0,0,0,0,0,0"


def _write_stats_file(
    file_path: Path,
    sub_csv_row: str,
    *,
    sens_scale: str = "Overwatch",
    horizontal_sens: str = "2.3456",
    sens_increment: str | None = None,
    dpi: str | None = None,
    extra_line: str | None = None,
    scenario: str = SCENARIO_NAME,
    score: str = "123.45",
) -> None:
    """Write a synthetic stats file in the key-value order KovaaK's uses.

    ``Sens Increment:`` comes before ``Horiz Sens:`` and ``DPI:`` after it, as real
    post-2024 files have them, so a conversion really has to wait for the
    whole key-value tail instead of running inline on the sensitivity line.
    Omitting both optional fields writes a legacy (2019-2021) file.
    ``extra_line`` appends one raw line verbatim, for the malformed shapes a
    mid-write file has.
    """
    lines = [f"Score:,{score}", f"Sens Scale:,{sens_scale}"]
    if sens_increment is not None:
        lines.append(f"Sens Increment:,{sens_increment}")
    lines.append(f"Horiz Sens:,{horizontal_sens}")
    lines.append(f"Vert Sens:,{horizontal_sens}")
    if dpi is not None:
        lines.append(f"DPI:,{dpi}")
    if extra_line is not None:
        lines.append(extra_line)
    lines += [f"Scenario:,{scenario}", SUB_CSV_HEADER, sub_csv_row, ""]
    file_path.write_text("\n".join(lines), encoding="utf-8")


def _extract_written_file(
    name: str, *, end_stamp: str = "2025.01.01-10.00.00", **fields
) -> RunData | None:
    """Write one synthetic stats file, parse it, and clean it up.

    ``end_stamp`` is the time in the file's name, which is when the run ended.
    """
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "generated"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    file_path = fixtures_dir / f"{name} - Challenge - {end_stamp} Stats.csv"
    try:
        _write_stats_file(file_path, DAMAGE_SUB_CSV_ROW, **fields)
        return extract_data_from_file(str(file_path))
    finally:
        file_path.unlink(missing_ok=True)


def test_load_csv_replaces_scenario_stats_object(monkeypatch) -> None:
    first_run = RunData(
        datetime_object=datetime(2026, 7, 1, 12, 0, 0),
        score=100,
        sens_scale="cm/360",
        horizontal_sens=40,
        scenario="1w4ts",
        accuracy=0.5,
    )
    second_run = RunData(
        datetime_object=datetime(2026, 7, 2, 12, 0, 0),
        score=150,
        sens_scale="cm/360",
        horizontal_sens=40,
        scenario="1w4ts",
        accuracy=0.6,
    )
    runs = iter([first_run, second_run])
    monkeypatch.setattr(data_service, "extract_data_from_file", lambda _f: next(runs))
    monkeypatch.setattr(data_service, "kovaaks_database", {})
    monkeypatch.setattr(
        data_service,
        "run_database",
        SortedList(key=lambda run: run.datetime_object),
    )

    assert data_service.load_csv_file_into_database("first.csv")
    stats_before = data_service.get_scenario_stats("1w4ts")

    assert data_service.load_csv_file_into_database("second.csv")
    stats_after = data_service.get_scenario_stats("1w4ts")

    # Concurrent readers bind the stats object once; updates must replace it
    # so a bound object never shows a torn mid-update field combination.
    assert stats_after is not stats_before
    assert stats_before.number_of_runs == 1
    assert stats_before.high_score == 100
    assert stats_after.number_of_runs == 2
    assert stats_after.high_score == 150
    assert stats_after.date_last_played == datetime(2026, 7, 2, 12, 0, 0)


def test_get_scenario_stats_snapshot_maps_every_scenario(monkeypatch) -> None:
    stats = ScenarioStats(
        date_last_played=datetime(2026, 7, 1, 12, 0, 0),
        number_of_runs=3,
        high_score=500,
    )
    monkeypatch.setattr(
        data_service,
        "kovaaks_database",
        {"1w4ts": {"scenario_stats": stats}},
    )

    snapshot = data_service.get_scenario_stats_snapshot()

    assert snapshot == {"1w4ts": stats}
    assert snapshot["1w4ts"] is stats


def test_extract_data_from_file_parses_valid_file() -> None:
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "generated"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    file_path = fixtures_dir / "1w4ts - Challenge - 2025.01.01-10.00.00 Stats.csv"
    try:
        _write_stats_file(file_path, DAMAGE_SUB_CSV_ROW)

        run = extract_data_from_file(str(file_path))

        assert run is not None
        assert run.score == 123.45
        assert run.sens_scale == "Overwatch"
        assert run.horizontal_sens == 2.3456
        assert run.scenario == "1w4ts"
        assert run.accuracy == 0.5
        assert run.shots_fired == 100
    finally:
        file_path.unlink(missing_ok=True)


@pytest.mark.parametrize(
    "score",
    [
        "nan",
        "NaN",
        "+nan",
        "-nan",
        "inf",
        "+inf",
        "-inf",
        "Infinity",
        "-Infinity",
        "1e309",
        "-1e309",
    ],
)
def test_extract_data_from_file_rejects_non_finite_scores(score) -> None:
    run = _extract_written_file("non-finite-score", score=score)

    assert run is None


@pytest.mark.parametrize("scenario", ["", "   "])
def test_extract_data_from_file_rejects_a_blank_scenario_name(scenario) -> None:
    """KovaaK's has written ``Scenario:,`` with no name (seen 2026-10-09, -30)."""
    run = _extract_written_file("blank-scenario", scenario=scenario)

    assert run is None


@pytest.mark.parametrize("score", ["0", "-1", "123.456789", "1e20"])
def test_extract_data_from_file_preserves_finite_scores(score) -> None:
    run = _extract_written_file("finite-score", score=score)

    assert run is not None
    assert run.score == float(score)


def test_non_finite_score_cannot_poison_a_known_typical_score(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(data_service, "kovaaks_database", {})
    monkeypatch.setattr(
        data_service, "run_database", SortedList(key=lambda run: run.datetime_object)
    )
    start = datetime(2026, 5, 1, 10)
    for index in range(21):
        stamp = (start + timedelta(minutes=index * 2)).strftime("%Y.%m.%d-%H.%M.%S")
        path = tmp_path / f"1w4ts - Challenge - {stamp} Stats.csv"
        _write_stats_file(
            path, DAMAGE_SUB_CSV_ROW, score="nan" if index == 19 else "123.45"
        )
        data_service.load_csv_file_into_database(str(path))

    snapshot = data_service.get_all_runs()
    values = build_typical_scores(snapshot, split_into_play_sessions(snapshot))

    assert len(snapshot) == len(values) == 20
    assert not values[-2].known
    assert values[-1].known
    assert values[-1].median == 123.45
    assert format_typical_score(values[-1].median, values[-1].runs) == "123.45"
    assert data_service.get_scenario_stats(SCENARIO_NAME).number_of_runs == 20


def test_shots_fired_is_the_count_of_the_weapon_row_accuracy_came_from() -> None:
    """A file can list two weapons, and only the first row is read.

    The shots and the accuracy have to be the same row's, or the list would
    show an accuracy beside a shot count it was not worked out from.
    """
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "generated"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    file_path = fixtures_dir / "two-guns - Challenge - 2025.01.01-10.00.00 Stats.csv"
    try:
        _write_stats_file(file_path, "Rifle,80,60,75,100\nPistol,40,10,5,10")

        run = extract_data_from_file(str(file_path))

        assert run is not None
        assert run.shots_fired == 80
        assert run.accuracy == 0.75
    finally:
        file_path.unlink(missing_ok=True)


def test_a_run_record_built_without_shots_has_none_and_not_zero() -> None:
    run = RunData(
        datetime_object=datetime(2026, 7, 1, 12, 0, 0),
        score=1.0,
        sens_scale="cm/360",
        horizontal_sens=40.0,
        scenario=SCENARIO_NAME,
        accuracy=0.5,
    )

    assert run.shots_fired is None


def test_extract_data_from_file_reads_the_hash_and_the_file_name() -> None:
    run = _extract_written_file(
        "hashed", extra_line="Hash:,b084b3c448c9417a770afac883f6a1a2"
    )

    assert run is not None
    assert run.scenario_hash == "b084b3c448c9417a770afac883f6a1a2"
    assert run.stats_file_name == "hashed - Challenge - 2025.01.01-10.00.00 Stats.csv"


@pytest.mark.parametrize(
    "hash_line",
    [
        pytest.param(None, id="no Hash line"),
        pytest.param("Hash:", id="a Hash line with no value column yet"),
        pytest.param("Hash:,", id="an empty Hash value"),
    ],
)
def test_extract_data_from_file_loads_a_file_with_no_usable_hash(hash_line) -> None:
    """A hash is never worth the run: without one the run still loads."""
    run = _extract_written_file("unhashed", extra_line=hash_line)

    assert run is not None
    assert run.score == 123.45
    assert run.scenario_hash is None


# --- Reloads, FOV, its scale, and Avg FPS ------------------------------------

REAL_ORDER_DEFAULTS = {
    "reloads": "Reloads:,3",
    "fov": "FOV:,103.0",
    "fov_scale": "FOVScale:,Overwatch",
    "avg_fps": "Avg FPS:,689.233032",
}


def _extract_real_order_file(tmp_path: Path, **lines: str | None) -> RunData | None:
    """Parse a stats file written in the order KovaaK's writes one.

    ``Reloads:`` is before ``Score:``, and ``FOV:``, ``FOVScale:`` and
    ``Avg FPS:`` follow the sensitivity lines, as in a real file and unlike
    ``_write_stats_file``. Each keyword names one of those four lines, and
    replaces it with its raw text, or leaves it out with ``None``.
    """
    chosen = {**REAL_ORDER_DEFAULTS, **lines}
    body = [
        "Kill #,Timestamp,Bot,Weapon,TTK,Shots,Hits,Accuracy",
        "",
        SUB_CSV_HEADER,
        DAMAGE_SUB_CSV_ROW,
        "",
        "Kills:,0",
        chosen["reloads"],
        "Score:,123.45",
        f"Scenario:,{SCENARIO_NAME}",
        "Challenge Start:,09:59:00.000",
        "",
        "Sens Scale:,cm/360",
        "Horiz Sens:,40.8",
        "DPI:,1600",
        chosen["fov"],
        chosen["fov_scale"],
        "Resolution:,3840x2160",
        chosen["avg_fps"],
        "",
    ]
    file_path = (
        tmp_path / f"{SCENARIO_NAME} - Challenge - 2025.01.01-10.00.00 Stats.csv"
    )
    file_path.write_text(
        "\n".join(line for line in body if line is not None), encoding="utf-8"
    )
    return extract_data_from_file(str(file_path))


def test_a_real_file_reads_its_reloads_fov_scale_and_avg_fps(tmp_path) -> None:
    run = _extract_real_order_file(tmp_path)

    assert run is not None
    assert (run.reloads, run.fov, run.fov_scale, run.avg_fps) == (
        3,
        103.0,
        "Overwatch",
        689.233032,
    )


# Each bad case: the line missing, the line with no value column yet, an
# empty value, a value that is not a number, and values out of the field's
# range.
UNUSABLE_COUNTS = [
    None,
    "Reloads:",
    "Reloads:,",
    "Reloads:,abc",
    "Reloads:,-1",
    "Reloads:,1.5",
]
UNUSABLE_FOVS = [
    None,
    "FOV:",
    "FOV:,",
    "FOV:,abc",
    "FOV:,0",
    "FOV:,-103",
    "FOV:,inf",
    "FOV:,nan",
]
UNUSABLE_FPS = [
    None,
    "Avg FPS:",
    "Avg FPS:,",
    "Avg FPS:,abc",
    "Avg FPS:,-1",
    "Avg FPS:,inf",
    "Avg FPS:,nan",
    # KovaaK's 2.0.3 to 2.0.5 wrote the key with no colon.
    "Avg FPS",
    "Avg FPS,",
    "Avg FPS,abc",
    "Avg FPS,-1",
    "Avg FPS,inf",
    "Avg FPS,nan",
]


@pytest.mark.parametrize(
    ("field", "line"),
    [("reloads", line) for line in UNUSABLE_COUNTS]
    + [("fov", line) for line in UNUSABLE_FOVS]
    + [("avg_fps", line) for line in UNUSABLE_FPS],
)
def test_an_unusable_line_costs_its_field_only_and_never_the_run(
    tmp_path, field, line
) -> None:
    """Unknown is never read as zero, and the run keeps everything else."""
    run = _extract_real_order_file(tmp_path, **{field: line})

    assert run is not None
    assert run.score == 123.45
    assert run.run_length == timedelta(minutes=1)
    assert getattr(run, field) is None
    others = {
        "reloads": 3,
        "fov": 103.0,
        "fov_scale": "Overwatch",
        "avg_fps": 689.233032,
    }
    del others[field]
    assert {name: getattr(run, name) for name in others} == others


@pytest.mark.parametrize(
    ("line", "value"),
    [
        ("Reloads:,0", 0),
        ("Reloads:,22", 22),
    ],
)
def test_zero_reloads_is_a_real_count(tmp_path, line, value) -> None:
    run = _extract_real_order_file(tmp_path, reloads=line)

    assert run is not None
    assert run.reloads == value


@pytest.mark.parametrize(
    ("line", "value"),
    [("FOV:,106.5", 106.5), ("FOV:,70.0", 70.0)],
)
def test_an_fov_keeps_its_decimals(tmp_path, line, value) -> None:
    run = _extract_real_order_file(tmp_path, fov=line)

    assert run is not None
    assert run.fov == value


def test_an_avg_fps_of_zero_is_a_real_reading(tmp_path) -> None:
    run = _extract_real_order_file(tmp_path, avg_fps="Avg FPS:,0")

    assert run is not None
    assert run.avg_fps == 0


def test_an_avg_fps_line_with_no_colon_is_read(tmp_path) -> None:
    """KovaaK's 2.0.3 to 2.0.5 wrote ``Avg FPS,`` with no colon."""
    run = _extract_real_order_file(tmp_path, avg_fps="Avg FPS,298.433838")

    assert run is not None
    assert run.avg_fps == 298.433838


@pytest.mark.parametrize(
    ("line", "scale"),
    [
        pytest.param("FOVScale:,Overwatch", "Overwatch", id="a name"),
        pytest.param(
            "FOVScale:,Battlefield V/1/Hardline",
            "Battlefield V/1/Hardline",
            id="a name as the file writes it",
        ),
        pytest.param("FOVScale:,", None, id="an empty value"),
        pytest.param("FOVScale:", None, id="no value column yet"),
        pytest.param(None, None, id="no line, as in older files"),
    ],
)
def test_a_scale_is_kept_as_the_file_writes_it_and_never_costs_the_fov(
    tmp_path, line, scale
) -> None:
    run = _extract_real_order_file(tmp_path, fov_scale=line)

    assert run is not None
    assert run.fov_scale == scale
    assert run.fov == 103.0


# --- Run start and run length ------------------------------------------------


def _extract_timed_file(
    *timing_lines: str, end_stamp: str = "2025.01.01-10.00.00"
) -> RunData:
    """Parse a synthetic stats file that carries the given timing lines.

    The run ends at 10:00:00 on 2025-01-01 unless ``end_stamp`` says otherwise.
    A timing line never costs the run, so the run is asserted here.
    """
    run = _extract_written_file(
        "timed", end_stamp=end_stamp, extra_line="\n".join(timing_lines)
    )
    assert run is not None
    assert run.score == 123.45
    return run


def test_a_run_reads_its_start_and_its_length() -> None:
    # The three lines a file from 2024 on carries, in the game's own order.
    run = _extract_timed_file(
        "Challenge Start:,09:59:00.250", "Pause Count:,0", "Pause Duration:,0"
    )

    assert run.datetime_object == datetime(2025, 1, 1, 10, 0, 0)
    assert run.run_start == datetime(2025, 1, 1, 9, 59, 0, 250000)
    assert run.run_length == timedelta(seconds=59.75)


def test_a_start_after_the_ends_time_of_day_is_the_day_before() -> None:
    # ``Challenge Start:`` has no date, so a run that crossed midnight reads
    # as starting later in the day than it ended.
    run = _extract_timed_file(
        "Challenge Start:,23:59:20.500",
        "Pause Duration:,0",
        end_stamp="2025.01.02-00.00.20",
    )

    assert run.run_start == datetime(2025, 1, 1, 23, 59, 20, 500000)
    assert run.run_length == timedelta(seconds=59.5)


@pytest.mark.parametrize(
    ("challenge_start", "pause_duration", "expected_start"),
    [
        pytest.param("09:55:00.000", "240", datetime(2025, 1, 1, 9, 55), id="4 min"),
        # The pause is left out of the length, never out of the span: this run
        # would lose its start if the hour counted toward its length.
        pytest.param("08:59:00.000", "3600", datetime(2025, 1, 1, 8, 59), id="1 hour"),
        pytest.param(
            "09:58:52.500",
            "7.5",
            datetime(2025, 1, 1, 9, 58, 52, 500000),
            id="a fraction of a second",
        ),
    ],
)
def test_paused_time_is_left_out_of_the_length_and_not_out_of_the_start(
    challenge_start, pause_duration, expected_start
) -> None:
    run = _extract_timed_file(
        f"Challenge Start:,{challenge_start}", f"Pause Duration:,{pause_duration}"
    )

    assert run.run_start == expected_start
    assert run.run_length == timedelta(seconds=60)


def test_a_pause_larger_than_the_span_leaves_no_start_and_no_length() -> None:
    # What the two days of 2021 files look like, where the game wrote the
    # pause as a running total for the whole time it was open.
    run = _extract_timed_file("Challenge Start:,09:59:00.000", "Pause Duration:,120")

    assert run.run_start is None
    assert run.run_length is None


@pytest.mark.parametrize(
    "challenge_start_line",
    [
        pytest.param("", id="no Challenge Start line"),
        pytest.param("Challenge Start:", id="no value column yet"),
        pytest.param("Challenge Start:,", id="an empty value"),
        pytest.param("Challenge Start:,soon", id="not a time"),
        pytest.param("Challenge Start:,09:59", id="no seconds"),
        pytest.param("Challenge Start:,25:00:00.000", id="hour out of range"),
        pytest.param("Challenge Start:,09:75:00.000", id="minute out of range"),
        pytest.param("Challenge Start:,09:59:00.000+01:00", id="a time zone"),
        pytest.param("Challenge Start:,2025-01-01 09:59:00.000", id="a date"),
    ],
)
def test_a_file_with_no_usable_challenge_start_has_no_start_and_no_length(
    challenge_start_line,
) -> None:
    """A missing or malformed start costs the start and the length, never the run."""
    run = _extract_timed_file(challenge_start_line, "Pause Duration:,0")

    assert run.run_start is None
    assert run.run_length is None


def _extract_named_file(folder: Path, name: str, challenge_start: str) -> RunData:
    """Parse a stats file called ``name`` that carries a start and no pause."""
    path = folder / name
    _write_stats_file(
        path,
        DAMAGE_SUB_CSV_ROW,
        extra_line=f"Challenge Start:,{challenge_start}\nPause Duration:,0",
    )
    run = extract_data_from_file(str(path))
    assert run is not None
    assert run.score == 123.45
    return run


@pytest.mark.parametrize(
    "name",
    [
        pytest.param("Smoothsphere Viscose", id="an ordinary name"),
        # The token is in the scenario's own name, not before the timestamp.
        pytest.param("Pasu - Challenge - Small", id="the token inside the name"),
        pytest.param("Challenge", id="a scenario called Challenge"),
    ],
)
def test_a_freeplay_file_has_no_start_and_no_length(tmp_path, name) -> None:
    """Its ``Challenge Start:`` is the last challenge's, here 24.6 seconds back."""
    run = _extract_named_file(
        tmp_path, f"{name} - 2026.10.10-17.15.24 Stats.csv", "17:14:59.391"
    )

    assert run.datetime_object == datetime(2026, 10, 10, 17, 15, 24)
    assert run.run_start is None
    assert run.run_length is None


@pytest.mark.parametrize(
    "name", ["Pasu - Challenge - Small", "Challenge", "Pasu - Challenge"]
)
def test_a_challenge_of_a_scenario_named_like_the_token_keeps_its_length(
    tmp_path, name
) -> None:
    run = _extract_named_file(
        tmp_path, f"{name} - Challenge - 2026.10.10-17.15.24 Stats.csv", "17:14:24.500"
    )

    assert run.run_start == datetime(2026, 10, 10, 17, 14, 24, 500000)
    assert run.run_length == timedelta(seconds=59.5)


def test_a_freeplay_files_left_over_start_cannot_hold_a_session_together(
    tmp_path,
) -> None:
    """It joins a session by its end, as any run with no start does.

    Its left-over start is 20 minutes after the challenge before it ended,
    and its end 35 minutes after.
    """
    challenge = _extract_named_file(
        tmp_path, "1w4ts - Challenge - 2025.01.01-10.00.00 Stats.csv", "09:59:00.000"
    )
    freeplay = _extract_named_file(
        tmp_path, "1w4ts - 2025.01.01-10.35.00 Stats.csv", "10:20:00.000"
    )
    soon_after = _extract_named_file(
        tmp_path, "1w4ts - 2025.01.01-10.30.00 Stats.csv", "09:59:00.000"
    )

    assert len(split_into_play_sessions([challenge, freeplay])) == 2
    assert len(split_into_play_sessions([challenge, soon_after])) == 1


def test_a_missing_pause_duration_subtracts_nothing() -> None:
    # Files from 2020 and 2021 carry a start and no pause lines.
    run = _extract_timed_file("Challenge Start:,09:59:00.000")

    assert run.run_start == datetime(2025, 1, 1, 9, 59)
    assert run.run_length == timedelta(seconds=60)


@pytest.mark.parametrize(
    "pause_duration_line",
    [
        pytest.param("Pause Duration:", id="no value column yet"),
        pytest.param("Pause Duration:,", id="an empty value"),
        pytest.param("Pause Duration:,soon", id="not a number"),
        pytest.param("Pause Duration:,-5", id="negative"),
        pytest.param("Pause Duration:,nan", id="nan"),
        pytest.param("Pause Duration:,inf", id="infinite"),
        # Finite, and more seconds than a time span can hold.
        pytest.param("Pause Duration:,1e300", id="overflowing"),
    ],
)
def test_an_unreadable_pause_duration_costs_the_start_and_the_length_not_the_run(
    pause_duration_line,
) -> None:
    """A pause line that is there and can't be read is an unknown pause.

    Reading it as no pause would count the paused time as playing time, and
    the length would be wrong instead of unknown.
    """
    run = _extract_timed_file("Challenge Start:,09:59:00.000", pause_duration_line)

    assert run.run_start is None
    assert run.run_length is None


@pytest.mark.parametrize(
    "challenge_start",
    [
        # A reset-shaped file. The end is in whole seconds and the start has
        # milliseconds, so the start can land a fraction of a second after the
        # end, which reads as a run of almost a day.
        pytest.param("09:59:59.500", id="half a second before the end"),
        pytest.param("10:00:00.300", id="a fraction of a second after the end"),
    ],
)
def test_a_start_within_a_second_of_the_end_is_not_trusted(challenge_start) -> None:
    run = _extract_timed_file(f"Challenge Start:,{challenge_start}")

    assert run.run_start is None
    assert run.run_length is None


@pytest.mark.parametrize(
    ("challenge_start", "expected_seconds"),
    [
        pytest.param("09:59:59.000", 1, id="one second"),
        pytest.param("09:40:00.000", 1200, id="a 20-minute run"),
        pytest.param("09:30:00.000", 1800, id="exactly the session limit"),
    ],
)
def test_a_length_from_one_second_to_the_session_limit_keeps_its_start(
    challenge_start, expected_seconds
) -> None:
    run = _extract_timed_file(f"Challenge Start:,{challenge_start}")

    assert run.run_start is not None
    assert run.run_length == timedelta(seconds=expected_seconds)
    assert run.datetime_object - run.run_start == run.run_length


@pytest.mark.parametrize(
    "challenge_start",
    [
        pytest.param("09:29:59.999", id="a millisecond over the session limit"),
        pytest.param("09:20:00.000", id="a 40-minute run"),
        # What a run played while the clock went forward looks like.
        pytest.param("08:59:00.000", id="a span of an hour plus a run"),
    ],
)
def test_a_length_over_the_session_limit_loses_its_start(challenge_start) -> None:
    run = _extract_timed_file(f"Challenge Start:,{challenge_start}")

    assert run.run_start is None
    assert run.run_length is None


@pytest.mark.parametrize(
    ("end_stamp", "challenge_start", "pause_duration"),
    [
        # Moving the start back a day leaves the calendar.
        pytest.param("0001.01.01-00.00.20", "23:59:20.500", "0", id="first day"),
        # The largest whole number of seconds a time span holds.
        pytest.param(
            "2025.01.01-10.00.00", "09:59:00.000", "86399999999999", id="huge pause"
        ),
    ],
)
def test_timing_arithmetic_out_of_range_costs_the_start_and_the_length_not_the_run(
    end_stamp, challenge_start, pause_duration
) -> None:
    """Nothing past the parser's own handler may raise.

    ``initialize_kovaaks_data`` has no guard of its own around
    ``extract_data_from_file``, so an exception here would end the startup
    scan and lose every run after the file that raised it.
    """
    run = _extract_timed_file(
        f"Challenge Start:,{challenge_start}",
        f"Pause Duration:,{pause_duration}",
        end_stamp=end_stamp,
    )

    assert run.run_start is None
    assert run.run_length is None


def test_the_longest_trusted_run_never_exceeds_the_session_limit() -> None:
    """The bound that trusts a start may not pass either of its two ceilings.

    Above the session limit, a start left over from an earlier run could hide
    a break that should have ended a session. Above an hour, a run played
    while the clock went forward would be trusted.
    """
    assert data_service.MAX_RUN_LENGTH <= PLAY_SESSION_BREAK_LIMIT
    assert data_service.MAX_RUN_LENGTH <= timedelta(hours=1)
    assert data_service.MIN_RUN_LENGTH < data_service.MAX_RUN_LENGTH


def test_extract_data_from_file_tolerates_missing_damage_columns() -> None:
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "generated"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    file_path = (
        fixtures_dir / "short-damage - Challenge - 2025.01.01-10.00.00 Stats.csv"
    )
    try:
        _write_stats_file(file_path, "Rifle,100,50")

        run = extract_data_from_file(str(file_path))

        assert run is not None
        assert run.accuracy == 0.5
    finally:
        file_path.unlink(missing_ok=True)


def test_extract_data_from_file_returns_none_for_truncated_sub_csv_row() -> None:
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "generated"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    file_path = fixtures_dir / "truncated - Challenge - 2025.01.01-10.00.00 Stats.csv"
    try:
        _write_stats_file(file_path, "Rifle,100")

        assert extract_data_from_file(str(file_path)) is None
    finally:
        file_path.unlink(missing_ok=True)


def test_extract_data_from_file_returns_none_for_unreadable_file() -> None:
    """An unopenable CSV — locked or deleted mid-scan — drops the run, not the app."""
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "generated"
    file_path = fixtures_dir / "gone - Challenge - 2025.01.01-10.00.00 Stats.csv"
    assert not file_path.exists()

    assert extract_data_from_file(str(file_path)) is None


def test_extract_data_from_file_returns_none_for_mid_write_line() -> None:
    """A "Score:" line with no value column yet is what a mid-write file looks like."""
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "generated"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    file_path = fixtures_dir / "midwrite - Challenge - 2025.01.01-10.00.00 Stats.csv"
    try:
        file_path.write_text("Score:\n", encoding="utf-8")

        assert extract_data_from_file(str(file_path)) is None
    finally:
        file_path.unlink(missing_ok=True)


def test_extract_data_from_file_returns_none_when_shots_is_zero() -> None:
    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "generated"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    file_path = fixtures_dir / "zero-shots - Challenge - 2025.01.01-10.00.00 Stats.csv"
    try:
        _write_stats_file(file_path, "Rifle,0,0,0,0")

        assert extract_data_from_file(str(file_path)) is None
    finally:
        file_path.unlink(missing_ok=True)


def test_load_csv_file_into_database_reports_success(monkeypatch) -> None:
    run = RunData(
        datetime_object=datetime(2026, 7, 6, 12),
        score=123.45,
        sens_scale="Overwatch",
        horizontal_sens=2.0,
        scenario="Test Scenario",
        accuracy=0.5,
    )
    monkeypatch.setattr(data_service, "extract_data_from_file", lambda _path: run)
    monkeypatch.setattr(data_service, "kovaaks_database", {})
    monkeypatch.setattr(
        data_service,
        "run_database",
        SortedList([], key=lambda item: item.datetime_object),
    )

    assert data_service.load_csv_file_into_database("run.csv") is True
    assert data_service.get_scenario_stats("Test Scenario").number_of_runs == 1


def test_load_csv_file_into_database_reports_extract_failure(
    monkeypatch,
    caplog,
) -> None:
    monkeypatch.setattr(data_service, "extract_data_from_file", lambda _path: None)

    assert data_service.load_csv_file_into_database("broken.csv") is False
    assert 'Failed to get run data for CSV file: "broken.csv"' in caplog.messages


def test_initialize_kovaaks_data_logs_loaded_and_failed_counts(
    monkeypatch,
    tmp_path,
    caplog,
) -> None:
    # Real files through the real loader: stubbing load_csv_file_into_database
    # would stub out the very helper a future refactor could move the toast
    # into, leaving the queue assertion below unable to fail.
    _write_stats_file(
        tmp_path / "1w4ts - Challenge - 2025.01.01-10.00.00 Stats.csv",
        "Rifle,10,5,50,100",
    )
    # A "Score:" line with no value column -- what a mid-write file looks like,
    # the failure that motivated the watchdog-side toast.
    (tmp_path / "1w4ts - Challenge - 2025.01.01-11.00.00 Stats.csv").write_text(
        "Score:\n",
        encoding="utf-8",
    )
    (tmp_path / "ignored.txt").touch()
    monkeypatch.setattr(data_service, "kovaaks_database", {})
    monkeypatch.setattr(
        data_service,
        "run_database",
        SortedList([], key=lambda item: item.datetime_object),
    )
    file_watchdog.run_import_failure_queue.clear()

    with caplog.at_level(logging.DEBUG, logger=data_service.__name__):
        scanned_files = data_service.initialize_kovaaks_data(str(tmp_path))

    assert scanned_files == {
        str(tmp_path / "1w4ts - Challenge - 2025.01.01-10.00.00 Stats.csv"),
        str(tmp_path / "1w4ts - Challenge - 2025.01.01-11.00.00 Stats.csv"),
    }
    assert any(
        message.startswith(
            "CSV startup load complete: 2 scanned, 1 loaded, 1 failed in "
        )
        and message.endswith(" seconds.")
        for message in caplog.messages
    )
    # The good file really landed, so "1 loaded" counts a genuine store write.
    assert data_service.get_scenario_stats("1w4ts").number_of_runs == 1
    # Startup failures are batch information -- the counted log line above is
    # the whole report. Only the watchdog's live path toasts, so a rescan of a
    # directory full of unreadable CSVs must not queue a toast per file.
    assert file_watchdog.drain_run_import_failures() == []


# --- Scenario names ----------------------------------------------------------


@pytest.fixture
def empty_store(monkeypatch):
    monkeypatch.setattr(data_service, "kovaaks_database", {})
    monkeypatch.setattr(
        data_service,
        "run_database",
        SortedList([], key=lambda item: item.datetime_object),
    )


def _load_scenario_files(stats_dir: Path, *scenarios: str) -> None:
    """Write one stats file per scenario, named the way KovaaK's names them."""
    for scenario in scenarios:
        _write_stats_file(
            stats_dir / f"{scenario} - Challenge - 2025.01.01-10.00.00 Stats.csv",
            DAMAGE_SUB_CSV_ROW,
            scenario=scenario,
        )
    data_service.initialize_kovaaks_data(str(stats_dir))


def test_a_hyphenated_scenario_is_listed_in_full(empty_store, tmp_path) -> None:
    _load_scenario_files(tmp_path, "Anti-Centering Easy")

    names = data_service.get_scenario_names()

    assert names == ["Anti-Centering Easy"]
    assert "Anti" not in names


def test_scenarios_sharing_a_stem_stay_distinct(empty_store, tmp_path) -> None:
    _load_scenario_files(
        tmp_path,
        "Reflex Flick - Easy",
        "Reflex Flick - Fair",
        "Reflex Flick Wide - Easy",
    )

    assert data_service.get_scenario_names() == [
        "Reflex Flick - Easy",
        "Reflex Flick - Fair",
        "Reflex Flick Wide - Easy",
    ]


def test_every_listed_scenario_has_local_runs(empty_store, tmp_path) -> None:
    # The defect was a list entry the store could not resolve, which the page
    # reported as "No local runs found" for a scenario that had runs.
    _load_scenario_files(
        tmp_path,
        "Anti-Centering Easy",
        "Reflex Flick - Easy",
        "cA x-axis",
        "1w4ts",
    )

    names = data_service.get_scenario_names()

    assert len(names) == 4
    assert all(data_service.is_scenario_in_database(name) for name in names)


def test_a_scenario_with_no_parseable_run_is_not_listed(
    empty_store,
    tmp_path,
) -> None:
    broken_file = tmp_path / "Broken - Challenge - 2025.01.01-11.00.00 Stats.csv"
    broken_file.write_text("Score:\n", encoding="utf-8")
    _load_scenario_files(tmp_path, "1w4ts")

    assert data_service.get_scenario_names() == ["1w4ts"]


def test_an_empty_store_lists_no_scenarios(empty_store) -> None:
    assert data_service.get_scenario_names() == []


# --- Sensitivity normalization to cm/360 -------------------------------------


def test_a_cm360_file_keeps_the_value_it_recorded():
    # A run already on the cm/360 scale is the one case the conversion must not
    # touch, even though its file carries the same two fields.
    run = _extract_written_file(
        "native-cm360",
        sens_scale="cm/360",
        horizontal_sens="40",
        sens_increment="0.204107",
        dpi="1600",
    )

    assert run is not None
    assert run.horizontal_sens == 40.0
    assert run.sens_scale == "cm/360"
    assert run.recorded_sensitivity is None


@pytest.mark.parametrize(
    ("name", "raw_sens", "increment", "dpi", "expected_cm360"),
    [
        # Every row is a real (sens, increment, DPI) triple from the stats
        # corpus, with the cm/360 KovaaK's itself shows for it.
        ("valorant-0.2-1600", "0.2", "0.199886", "1600", 40.8),
        # The same increment at the DPI 368 runs were misrecorded under: the
        # recorded DPI is trusted as-is, so this really is 163.4.
        ("valorant-0.2-400", "0.2", "0.199886", "400", 163.4),
        ("valorant-0.16-1600", "0.16", "0.159909", "1600", 51.1),
        ("valorant-0.25-1600", "0.25", "0.249857", "1600", 32.7),
        ("valorant-0.3-1600", "0.3", "0.299829", "1600", 27.2),
    ],
)
def test_a_game_scale_run_converts_to_cm360(  # noqa: PLR0913
    name,
    raw_sens,
    increment,
    dpi,
    expected_cm360,
):
    run = _extract_written_file(
        name,
        sens_scale="Valorant",
        horizontal_sens=raw_sens,
        sens_increment=increment,
        dpi=dpi,
    )

    assert run is not None
    assert run.horizontal_sens == expected_cm360
    assert run.sens_scale == "cm/360"


def test_a_converted_run_keeps_the_setting_its_file_recorded():
    # Kept for the hover, and kept unrounded: the one decimal place its
    # cm/360 is rounded to would show this run as 0.2 Valorant, a setting it
    # was never played at.
    run = _extract_written_file(
        "recorded-0.16",
        sens_scale="Valorant",
        horizontal_sens="0.16",
        sens_increment="0.159909",
        dpi="1600",
    )

    assert run is not None
    assert run.horizontal_sens == 51.1
    assert run.recorded_sensitivity == RecordedSensitivity(
        value=0.16,
        scale="Valorant",
        dpi=1600.0,
    )


def test_converted_runs_leave_the_group_raw_rounding_collapsed_them_into():
    # Rounding the raw sensitivity to one decimal place put 0.16, 0.2, and 0.25
    # Valorant in one "0.2 Valorant" group. Converting first separates them,
    # because one decimal place is the right precision for centimeters.
    keys = set()
    for name, raw_sens, increment in [
        ("split-0.16", "0.16", "0.159909"),
        ("split-0.2", "0.2", "0.199886"),
        ("split-0.25", "0.25", "0.249857"),
    ]:
        run = _extract_written_file(
            name,
            sens_scale="Valorant",
            horizontal_sens=raw_sens,
            sens_increment=increment,
            dpi="1600",
        )
        assert run is not None
        keys.add(f"{run.horizontal_sens} {run.sens_scale}")

    assert keys == {"51.1 cm/360", "40.8 cm/360", "32.7 cm/360"}


def test_the_conversion_is_derived_from_the_increment_not_the_raw_sensitivity():
    # Rounded expectations cannot pin the mechanism: recomputing from the raw
    # sensitivity with the community yaw (0.07 rather than KovaaK's Valorant
    # 0.06996) gives 40.8214, which also rounds to 40.8. It is a relative
    # 5.7e-4 from the increment-derived value, so this tolerance fails it.
    assert data_service._cm360_from_increment(0.199886, 1600) == pytest.approx(
        40.8447, rel=1e-5
    )


def test_the_conversion_matches_kovaaks_own_valorant_formula():
    # ``resources/sensitivity converter/response.json`` is a capture of
    # kovaaks.com/webapp-backend/game-settings. Pinning the formula string
    # first makes the provenance of the constant part of the assertion.
    capture = json.loads(
        (
            Path(__file__).resolve().parents[1]
            / "resources"
            / "sensitivity converter"
            / "response.json"
        ).read_text(encoding="utf-8")
    )
    valorant = next(
        entry
        for entry in capture["SensitivityAndFov"]
        if entry["ScaleName"] == "Valorant"
    )

    assert valorant["Sens"]["IncrementFormula"] == "Sens * 0.06996"

    # The capture's own numbers for 0.2 Valorant at 1600 DPI, within the
    # precision the six-decimal ``Sens Increment`` field can record.
    assert data_service._cm360_from_increment(0.199886, 1600) == pytest.approx(
        2.54 * 360 / (0.2 * 0.06996 * 1600), rel=1e-5
    )


@pytest.mark.parametrize(
    ("name", "expected_cm360", "unrounded"),
    [
        # in/360 at sens 16 and counts/360 at sens 25600 both record increment
        # 360 / (16 * 1600) / 0.07, and both are 2.54 * 16 cm at 1600 DPI.
        ("in360", 40.6, 40.64),
        ("counts360", 40.6, 40.64),
    ],
)
def test_an_already_normalized_scale_converts_to_the_same_centimeters(
    name,
    expected_cm360,
    unrounded,
):
    # The corpus has no in/360 or counts/360 runs, so these are synthetic,
    # derived from the capture's own formulas for those two scales.
    run = _extract_written_file(
        name,
        sens_scale="in/360" if name == "in360" else "counts/360",
        horizontal_sens="16" if name == "in360" else "25600",
        sens_increment="0.200893",
        dpi="1600",
    )

    assert run is not None
    assert run.horizontal_sens == expected_cm360
    assert run.sens_scale == "cm/360"
    assert data_service._cm360_from_increment(0.200893, 1600) == pytest.approx(
        unrounded, rel=1e-5
    )


@pytest.mark.parametrize(
    ("name", "fields"),
    [
        ("no-dpi", {"sens_increment": "0.199886"}),
        ("no-increment", {"dpi": "1600"}),
        ("neither", {}),
        ("empty-dpi", {"sens_increment": "0.199886", "dpi": ""}),
        ("empty-increment", {"sens_increment": "", "dpi": "1600"}),
        ("zero-dpi", {"sens_increment": "0.199886", "dpi": "0"}),
        ("zero-increment", {"sens_increment": "0", "dpi": "1600"}),
        ("malformed-dpi", {"sens_increment": "0.199886", "dpi": "abc"}),
        ("malformed-increment", {"sens_increment": "abc", "dpi": "1600"}),
        # ``float()`` accepts these, so "parses as a number" is not the test.
        # An infinite increment would otherwise convert to 0.0 cm/360 and be
        # stored as if it were a real reading.
        ("infinite-dpi", {"sens_increment": "0.199886", "dpi": "inf"}),
        ("infinite-increment", {"sens_increment": "inf", "dpi": "1600"}),
        ("nan-dpi", {"sens_increment": "0.199886", "dpi": "nan"}),
        ("nan-increment", {"sens_increment": "nan", "dpi": "1600"}),
        # Finite and positive, but ``0.07 * increment * dpi`` underflows to zero
        # and the division raises outside the parser's exception handler.
        ("underflowing-increment", {"sens_increment": "5e-324", "dpi": "1600"}),
        ("underflowing-dpi", {"sens_increment": "0.199886", "dpi": "5e-324"}),
        # The same product overflowing the other way returns 0.0 centimeters.
        ("overflowing-increment", {"sens_increment": "1e308", "dpi": "1e308"}),
        # Finite, positive, and convertible, but 0.0130 cm rounds away at
        # cm/360's one decimal place. Storing that would invent a 0.0 cm/360
        # group rather than keep the run's recorded sensitivity.
        ("rounds-to-zero", {"sens_increment": "1000", "dpi": "1000"}),
    ],
)
def test_an_unusable_conversion_field_costs_the_conversion_not_the_run(
    name,
    fields,
):
    # Neither field joins the required-field check: a run is worth more than
    # its normalization, and the 2019-2021 files carry neither.
    run = _extract_written_file(
        name,
        sens_scale="Valorant",
        horizontal_sens="0.2",
        **fields,
    )

    assert run is not None
    assert run.horizontal_sens == 0.2
    assert run.sens_scale == "Valorant"
    assert run.score == 123.45
    # The "neither" row is a legacy file; every row stays unconverted.
    assert run.recorded_sensitivity is None


def test_a_mid_write_dpi_line_costs_the_conversion_not_the_run():
    # "DPI:" with no value column yet is what a half-written file looks like.
    # The required fields' own IndexError drops the run there; an optional
    # field's must not.
    run = _extract_written_file(
        "midwrite-dpi",
        sens_scale="Valorant",
        horizontal_sens="0.2",
        sens_increment="0.199886",
        extra_line="DPI:",
    )

    assert run is not None
    assert run.horizontal_sens == 0.2
    assert run.sens_scale == "Valorant"


def test_an_unusable_conversion_field_cannot_abort_the_startup_scan(
    monkeypatch,
    tmp_path,
):
    """A run the formula cannot use costs that conversion, not the whole scan.

    ``initialize_kovaaks_data`` has no guard of its own around
    ``extract_data_from_file``, so an exception raised past the parser's own
    handler ends the scan and every run after the bad file is lost, not just
    the one that provoked it.
    """
    _write_stats_file(
        tmp_path / "underflow - Challenge - 2025.01.01-10.00.00 Stats.csv",
        DAMAGE_SUB_CSV_ROW,
        sens_scale="Valorant",
        horizontal_sens="0.2",
        sens_increment="5e-324",
        dpi="1600",
    )
    _write_stats_file(
        tmp_path / "good - Challenge - 2025.01.01-11.00.00 Stats.csv",
        DAMAGE_SUB_CSV_ROW,
        sens_scale="Valorant",
        horizontal_sens="0.2",
        sens_increment="0.199886",
        dpi="1600",
    )
    monkeypatch.setattr(data_service, "kovaaks_database", {})
    monkeypatch.setattr(
        data_service,
        "run_database",
        SortedList([], key=lambda item: item.datetime_object),
    )

    data_service.initialize_kovaaks_data(str(tmp_path))

    # Both runs land: the unusable one keeps its recorded sensitivity.
    assert data_service.get_scenario_stats(SCENARIO_NAME).number_of_runs == 2
    keys = set(data_service.get_sensitivities_vs_runs(SCENARIO_NAME))
    assert keys == {"0.2 Valorant", "40.8 cm/360"}


def test_the_guarded_conversion_reports_unusable_inputs_as_none():
    # The pure helper still divides; the guard is what turns an arithmetic
    # failure, or a result that cannot be stored, into "no conversion".
    assert data_service._converted_cm360(0.199886, 1600) == 40.8
    assert data_service._converted_cm360(5e-324, 1600) is None
    assert data_service._converted_cm360(1e308, 1e308) is None
    # Rounds inside the guard, so a result that rounds away is rejected rather
    # than stored as a real 0.0 cm/360 reading, although the unrounded
    # conversion itself is a positive number.
    assert data_service._converted_cm360(1000, 1000) is None
    assert data_service._cm360_from_increment(1000, 1000) > 0


@pytest.mark.parametrize("raw_value", ["inf", "-inf", "nan", "0", "-1", "abc", ""])
def test_an_optional_field_only_accepts_a_finite_positive_number(raw_value):
    assert data_service._parse_optional_positive(raw_value) is None


# --- Sensitivity precision per scale ----------------------------------------


def _loaded_sensitivity_keys(stats_dir: Path, *runs: dict[str, str]) -> set[str]:
    """Scan one stats file per run into the store and return its group keys."""
    for minute, fields in enumerate(runs):
        _write_stats_file(
            stats_dir / f"run - Challenge - 2025.01.01-10.{minute:02d}.00 Stats.csv",
            DAMAGE_SUB_CSV_ROW,
            **fields,
        )
    data_service.initialize_kovaaks_data(str(stats_dir))
    return set(data_service.get_sensitivities_vs_runs(SCENARIO_NAME))


@pytest.mark.parametrize(
    ("raw_sens", "sens_scale"),
    [
        # One decimal place read this as 0.3 Valorant, a setting never played.
        ("0.32", "Valorant"),
        # One decimal place merged these into 2.4 and 4.8 Overwatch.
        ("2.38", "Overwatch"),
        ("4.75", "Overwatch"),
        # Two decimal places would still corrupt this: round(0.235, 2) is 0.23.
        ("0.235", "Valorant"),
    ],
)
def test_a_legacy_run_keeps_the_sensitivity_its_file_recorded(raw_sens, sens_scale):
    # A file without ``Sens Increment`` and ``DPI`` can't convert, so it keeps
    # its game scale, where the number is the setting the player typed.
    run = _extract_written_file(
        f"legacy-{raw_sens}",
        sens_scale=sens_scale,
        horizontal_sens=raw_sens,
    )

    assert run is not None
    assert run.horizontal_sens == float(raw_sens)
    assert run.sens_scale == sens_scale
    assert run.recorded_sensitivity is None


def test_legacy_settings_one_decimal_place_merged_stay_separate_groups(
    empty_store,
    tmp_path,
):
    keys = _loaded_sensitivity_keys(
        tmp_path,
        {"sens_scale": "Valorant", "horizontal_sens": "0.32"},
        {"sens_scale": "Overwatch", "horizontal_sens": "2.38"},
        {"sens_scale": "Overwatch", "horizontal_sens": "4.75"},
        {"sens_scale": "Overwatch", "horizontal_sens": "4.8"},
    )

    assert keys == {
        "0.32 Valorant",
        "2.38 Overwatch",
        "4.75 Overwatch",
        "4.8 Overwatch",
    }


def test_a_conversion_that_rounds_away_keeps_the_recorded_value_unrounded():
    # 0.013 cm/360 rounds to zero, so the run falls back to its game scale, and
    # a game-scale value is kept as recorded, not rounded to 0.3.
    run = _extract_written_file(
        "rounds-away-0.32",
        sens_scale="Valorant",
        horizontal_sens="0.32",
        sens_increment="1000",
        dpi="1000",
    )

    assert run is not None
    assert run.horizontal_sens == 0.32
    assert run.sens_scale == "Valorant"
    assert run.recorded_sensitivity is None


def test_a_fractional_native_cm360_value_rounds_to_one_decimal():
    run = _extract_written_file(
        "native-34.56",
        sens_scale="cm/360",
        horizontal_sens="34.56",
    )

    assert run is not None
    assert run.horizontal_sens == 34.6
    assert run.sens_scale == "cm/360"


def test_a_typed_and_a_converted_cm360_value_share_a_group(empty_store, tmp_path):
    # What the one decimal place is for: 0.2 Valorant at 1600 DPI converts to
    # 40.84 cm/360, a few hundredths from a player's typed 40.8.
    keys = _loaded_sensitivity_keys(
        tmp_path,
        {"sens_scale": "cm/360", "horizontal_sens": "40.8"},
        {
            "sens_scale": "Valorant",
            "horizontal_sens": "0.2",
            "sens_increment": "0.199886",
            "dpi": "1600",
        },
    )

    assert keys == {"40.8 cm/360"}


def test_cm360_values_are_bucketed_by_decimal_not_by_distance(empty_store, tmp_path):
    # Two thousandths apart, but on either side of a bucket edge, so they
    # stay apart: the rounding is not a tolerance that merges near values.
    keys = _loaded_sensitivity_keys(
        tmp_path,
        {"sens_scale": "cm/360", "horizontal_sens": "40.849"},
        {"sens_scale": "cm/360", "horizontal_sens": "40.851"},
    )

    assert keys == {"40.8 cm/360", "40.9 cm/360"}
