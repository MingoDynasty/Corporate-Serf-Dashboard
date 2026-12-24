"""Serve the real app with KovaaK's played by the test.

Run as a script, this is the app with every outbound request sent to the
test's own server, so a test can count what would leave the app. Imported, it
holds that server and the fixture that starts both.
"""

import json
import os
import runpy
import socket
import subprocess
import sys
import threading
import time
from collections import defaultdict, deque
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qsl, urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
FAKE_KOVAAKS = "CSD_TEST_FAKE_KOVAAKS"
# Every entry carries these three, and nothing the app keeps or says may.
NAME = "Zorblax the Unmistakable"
STEAM_ID = "76561190000424242"
COUNTRY = "Zubrowka"


def entry(rank, score=None, accuracy=77_300, cm360=52.0):
    """One leaderboard entry in KovaaK's shape, naming its player."""
    return {
        "rank": rank,
        "score": 2000 - rank if score is None else score,
        "steamId": STEAM_ID,
        "steamAccountName": NAME,
        "webappUsername": NAME,
        "country": COUNTRY,
        "kovaaksPlusActive": False,
        "attributes": {"accuracyDamage": accuracy, "cm360": cm360},
    }


class Answer:
    """What the fake KovaaK's answers one request, and when.

    A held answer waits for ``release``, which is how a test makes one slow.
    """

    def __init__(
        self,
        count=100,
        total=40_381,
        *,
        entries=None,
        status=200,
        reason=None,
        garbled=False,
        held=False,
    ):
        self.status = status
        self.reason = reason
        self.garbled = garbled
        self.body = {
            "page": 0,
            "max": 100,
            "total": total,
            "data": [entry(rank + 1) for rank in range(count)]
            if entries is None
            else entries,
        }
        self._released = threading.Event()
        if not held:
            self._released.set()

    def release(self):
        self._released.set()

    def wait(self):
        self._released.wait(timeout=60)


class FakeKovaaks:
    """Answer the app's requests from a queue per leaderboard, and record each."""

    def __init__(self):
        self.requests = []
        self._answers = defaultdict(deque)
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                asked = dict(parse_qsl(urlsplit(self.path).query))
                fake.requests.append(asked)
                queue = fake._answers[int(asked.get("leaderboardId", 0))]
                answer = queue.popleft() if queue else Answer()
                answer.wait()
                body = json.dumps(answer.body, indent=1).encode()
                try:
                    if answer.garbled:
                        # No blank line, so the body reads as broken headers.
                        self.wfile.write(b"HTTP/1.1 200 OK\r\nServer: x\r\n" + body)
                        return
                    self.send_response(answer.status, answer.reason)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass

            def log_message(self, *_args):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.address = f"http://127.0.0.1:{self._server.server_port}/"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def will_answer(self, leaderboard_id, *answers):
        """Queue answers for a leaderboard. With none left, it gets a good one."""
        self._answers[leaderboard_id].extend(answers)
        return answers[0]

    def asked(self):
        """Return the leaderboards asked for since the last call, in order."""
        asked, self.requests[:] = list(self.requests), []
        return [int(request["leaderboardId"]) for request in asked]

    def close(self):
        self._server.shutdown()
        self._server.server_close()


class State:
    """A scratch state root holding leaderboard IDs and stored leaderboards."""

    def __init__(self, folder, leaderboards):
        self.folder = folder
        cache = folder / "data" / "cache"
        self.stored = cache / "leaderboard" / "top_players"
        self.mapping = (
            cache / "scenario_leaderboards" / "scenario_name_to_leaderboard_id.json"
        )
        self.logs = folder / "data" / "logs"
        (folder / "stats").mkdir()
        self.mapping.parent.mkdir(parents=True)
        self.mapping.write_text(
            json.dumps(
                {
                    name: {"leaderboard_id": number, "source": "total-play"}
                    for name, number in leaderboards.items()
                }
            ),
            encoding="utf-8",
        )
        (folder / "data" / "settings.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "stats_dir": str(folder / "stats"),
                    "kovaaks_username": "",
                }
            ),
            encoding="utf-8",
        )

    def store(self, leaderboard_id, *, age=timedelta(0), count=100, total=1_234):
        """Write a stored copy of a leaderboard, as old as ``age``."""
        self.stored.mkdir(parents=True, exist_ok=True)
        (self.stored / f"{leaderboard_id}.json").write_text(
            json.dumps(
                {
                    "fetched_at": (datetime.now(UTC) - age).isoformat(),
                    "total_players": total,
                    "entries": [
                        {
                            "position": rank + 1,
                            "score": 1000 - rank,
                            "accuracy_damage": 60_000 + 100 * rank,
                            "cm360": 30 + rank / 10,
                        }
                        for rank in range(count)
                    ],
                }
            ),
            encoding="utf-8",
        )

    def forget(self, leaderboard_id):
        (self.stored / f"{leaderboard_id}.json").unlink(missing_ok=True)


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def serve(state, fake, port=None):
    """Run the app on a state root until the block ends, and yield its address."""
    port = port or _free_port()
    (state.folder / "config.toml").write_text(
        f'host = "127.0.0.1"\nport = {port}\ndebug = false\n', encoding="utf-8"
    )
    origin = f"http://127.0.0.1:{port}"
    output = state.folder / "server.log"
    with output.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve())],
            cwd=ROOT,
            env={
                **os.environ,
                "CSD_STATE_DIR": str(state.folder),
                "PYTHONPATH": str(ROOT),
                FAKE_KOVAAKS: fake.address,
            },
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(output.read_text(encoding="utf-8"))
                try:
                    with urlopen(origin + "/health", timeout=1):
                        break
                # A poll of a free port can connect to itself, and is then
                # answered with its own request.
                except URLError, TimeoutError, HTTPException:
                    time.sleep(0.1)
            else:
                raise RuntimeError("The app did not start.")
            yield origin
        finally:
            process.terminate()
            process.wait(timeout=15)


def _run_app_against_the_fake():
    import requests  # noqa: PLC0415

    send = requests.Session.request

    def send_to_the_fake(self, method, url, params=None, **kwargs):
        asked = {**(params or {}), "url": url}
        return send(self, method, os.environ[FAKE_KOVAAKS], params=asked, **kwargs)

    requests.Session.request = send_to_the_fake
    runpy.run_path(str(ROOT / "source" / "app.py"), run_name="__main__")


if __name__ == "__main__":
    _run_app_against_the_fake()
