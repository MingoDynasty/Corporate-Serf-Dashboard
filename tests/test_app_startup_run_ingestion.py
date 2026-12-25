"""Prove the scan-to-watchdog handoff with real CSVs and an actual observer."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

STARTUP_PROBE = """
import json
import threading
from pathlib import Path

import requests
import source.app as app
from source.kovaaks import data_service
from source.my_queue.message_queue import message_queue
from source.my_watchdog.file_watchdog import run_import_failure_queue

arrival = {arrival!r}
stats = Path({stats_dir!r})
names = {{
    phase: f"Startup probe - Challenge - 2026.10.23-12.00.{{second:02d}} Stats.csv"
    for phase, second in (("before", 0), ("gap", 1), ("live", 2))
}}
live_finished = threading.Event()
writes = []

def write_run(phase):
    (stats / names[phase]).write_text(
        "\\n".join([
            "Score:,100",
            "Sens Scale:,Overwatch",
            "Horiz Sens:,2",
            "Scenario:,Startup probe",
            data_service.POSSIBLE_SUB_CSV_HEADERS[0],
            "Rifle,10,5,50,100",
            "",
        ]),
        encoding="utf-8",
    )

def forbid_network(*args, **kwargs):
    raise AssertionError("The startup probe must stay offline")

requests.sessions.Session.request = forbid_network
write_run("before")
# An old unreadable CSV remains startup log information, with no live toast.
(stats / "Unreadable - Challenge - 2026.10.23-12.00.03 Stats.csv").write_text("Score:", encoding="utf-8")
original_load = data_service.load_csv_file_into_database

def record_load(path):
    loaded = original_load(path)
    if loaded:
        writes.append((Path(path).name, threading.current_thread().name))
    return loaded

data_service.load_csv_file_into_database = record_load
# The watchdog holds its own imported reference to the same loader.
import source.my_watchdog.file_watchdog as file_watchdog
file_watchdog.load_csv_file_into_database = record_load
OriginalObserver = app.Observer

class Observer(OriginalObserver):
    def start(self):
        if arrival == "before_observer_start":
            write_run("gap")
        super().start()
        if arrival == "after_observer_start":
            write_run("gap")

OriginalHandler = app.NewFileHandler

class Handler(OriginalHandler):
    def on_created(self, event):
        super().on_created(event)
        if Path(event.src_path).name == names["live"]:
            live_finished.set()

app.Observer = Observer
app.NewFileHandler = Handler
app.bind_server_socket = lambda *args, **kwargs: []

def serve(*args, **kwargs):
    write_run("live")
    assert live_finished.wait(15), "The real observer missed the live control"
    # Reconciliation and create events must finish before checking duplicates.
    observer = next(t for t in threading.enumerate() if isinstance(t, Observer))
    observer.event_queue.join()
    runs = data_service.get_all_runs()
    assert sorted(r.stats_file_name for r in runs) == sorted(names.values()), runs
    assert data_service.get_scenario_stats("Startup probe").number_of_runs == 3
    assert sorted(m.run_id for m in message_queue) == sorted([names["gap"], names["live"]])
    assert not run_import_failure_queue
    assert [name for name, thread in writes if thread == "MainThread"] == [names["before"]]
    assert len(writes) == 3, writes
    print("STARTUP_RESULT=" + json.dumps({{"runs": len(runs), "messages": len(message_queue)}}))

app.serve = serve
app.main()
"""

DELAY_PROBE = """
import queue
import statistics
import time
from pathlib import Path

import source.app as app
from watchdog.events import FileSystemEventHandler

stats = Path({stats_dir!r})
arrivals = queue.Queue()

# NewFileHandler waits before each parse, which would be timed as well.
class Handler(FileSystemEventHandler):
    def on_created(self, event):
        arrivals.put(time.perf_counter())

app.NewFileHandler = Handler
app.bind_server_socket = lambda *args, **kwargs: []

def serve(*args, **kwargs):
    delays = []
    for number in range(5):
        written = time.perf_counter()
        (stats / f"{{number}}.csv").touch()
        delays.append(arrivals.get(timeout=15) - written)
    # The median, so that one stall on a busy machine fails nothing.
    assert statistics.median(delays) < 0.5, delays
    print("DELAY_RESULT=prompt")

app.serve = serve
app.main()
"""


def _run_probe(
    tmp_path: Path, probe: str, **values: str
) -> subprocess.CompletedProcess[str]:
    """Run a probe against the app's own startup, in a state root of its own."""
    state_root = tmp_path / "state"
    stats_dir = state_root / "stats"
    stats_dir.mkdir(parents=True)
    (state_root / "config.toml").write_text("port = 8050\n", encoding="utf-8")
    (state_root / "data").mkdir()
    (state_root / "data" / "settings.json").write_text(
        json.dumps({"schema_version": 1, "stats_dir": str(stats_dir)}),
        encoding="utf-8",
    )
    return subprocess.run(
        [sys.executable, "-c", probe.format(stats_dir=str(stats_dir), **values)],
        cwd=state_root,
        env={
            **os.environ,
            "PYTHONPATH": str(REPO_ROOT),
            "CSD_STATE_DIR": str(state_root),
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


@pytest.mark.parametrize(
    "arrival",
    ["before_observer_start", "after_observer_start"],
)
def test_startup_imports_an_arrival_once_across_the_watchdog_handoff(
    tmp_path: Path,
    arrival: str,
) -> None:
    result = _run_probe(tmp_path, STARTUP_PROBE, arrival=arrival)

    assert result.returncode == 0, result.stdout + result.stderr
    assert 'STARTUP_RESULT={"runs": 3, "messages": 2}' in result.stdout


def test_the_observer_reports_a_new_file_without_a_visible_delay(
    tmp_path: Path,
) -> None:
    """Watchdog 7 can hold a file back for a second, and nothing else notices."""
    result = _run_probe(tmp_path, DELAY_PROBE)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "DELAY_RESULT=prompt" in result.stdout
