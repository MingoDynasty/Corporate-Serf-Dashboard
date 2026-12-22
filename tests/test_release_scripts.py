"""Guard the release distribution scripts' packaging invariants.

The installer hardcodes ``versions/<tag>/scripts/launch_bootstrap.ps1`` and
the bootstrap delegates to ``versions/<tag>/scripts/launcher.ps1``, so
renaming or dropping any of these files breaks installs at runtime with no
other gate failing.
"""

import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import zipfile
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import NamedTuple

import pytest

from source.utilities.paths import STATE_DIR_ENV_VAR

REPO_ROOT = Path(__file__).resolve().parents[1]

SCRIPT_PATHS = [
    REPO_ROOT / "get.ps1",
    REPO_ROOT / "install.ps1",
    REPO_ROOT / "scripts" / "launcher.ps1",
    REPO_ROOT / "scripts" / "launch_bootstrap.ps1",
]


def test_release_scripts_exist():
    for script in SCRIPT_PATHS:
        assert script.is_file(), f"missing release script {script.name}"


def test_release_scripts_are_bom_free():
    # Windows editors like to add a BOM on save; these files are fetched raw
    # and executed, and the serialization convention keeps every
    # machine-consumed file BOM-free.
    for script in SCRIPT_PATHS:
        head = script.read_bytes()[:3]
        assert head != b"\xef\xbb\xbf", f"{script.name} has a UTF-8 BOM"


def test_bootstrap_carries_version_marker():
    # The launcher replaces the installed bootstrap only on a higher marker;
    # a template without one (parsed as 0) could never ship a fix.
    text = (REPO_ROOT / "scripts" / "launch_bootstrap.ps1").read_text(encoding="utf-8")
    assert re.search(r"^# csd-bootstrap-version: \d+$", text, flags=re.MULTILINE)


def _endpoint_probe_script() -> str:
    """Return the one-liner ``Get-ConfiguredEndpoint`` runs as ``python -c``.

    The launcher's only parsing contract with the app is the last line this
    prints, so the test drives the real snippet out of the real script rather
    than a copy that could drift. It lives in a here-string, which is what
    lets it carry Python's single quotes with no escaping.
    """
    launcher = (REPO_ROOT / "scripts" / "launcher.ps1").read_text(encoding="utf-8")
    match = re.search(
        r"^[$]EndpointProbeSnippet = @'\r?\n(.*?)\r?\n'@$",
        launcher,
        flags=re.MULTILINE | re.DOTALL,
    )
    assert match is not None, "launcher.ps1 has no $EndpointProbeSnippet here-string"
    return match.group(1)


def test_launcher_endpoint_capture_takes_stdout_only() -> None:
    """Merging stderr into the capture makes the parse a coin flip.

    The loader's warning and its print line travel on separate pipes, so the
    order they merge in is not guaranteed. Measured at roughly one run in
    sixty, the unknown-key warning arrived last, and a "last line wins" parse
    then read the warning and fell back to `8050` -- an intermittent
    wrong-port kill for anyone with a typo in `config.toml`. Nothing reads the
    stderr text, so it is discarded rather than ordered.
    """
    launcher = (REPO_ROOT / "scripts" / "launcher.ps1").read_text(encoding="utf-8")
    match = re.search(r"^\s*[$]endpointText = .*$", launcher, flags=re.MULTILINE)
    assert match is not None, "launcher.ps1 has no $endpointText capture"
    capture = match.group(0)
    assert "2>$null" in capture, capture
    assert "2>&1" not in capture, capture


def test_launcher_endpoint_snippet_carries_no_double_quote() -> None:
    """Windows PowerShell 5.1 silently eats them, and the shortcut runs 5.1.

    5.1 re-quotes a native command's argument without escaping the double
    quotes inside it, so ``print(f"{c.port} {c.host}")`` reached python as
    ``print(f{c.port}`` and exited with a SyntaxError. The launcher then took
    its fallback and probed 8050 on 127.0.0.1 whatever the config said. The
    subprocess call below cannot catch this -- Python quotes its arguments
    properly -- so the shape of the snippet is asserted directly.
    """
    assert '"' not in _endpoint_probe_script()


@pytest.mark.parametrize(
    ("config_body", "expected"),
    [
        ("port = 8050\n", ["8050", "127.0.0.1", "True"]),
        (
            "port = 8050\nopen_browser_on_launch = false\n",
            ["8050", "127.0.0.1", "False"],
        ),
    ],
)
def test_launcher_endpoint_snippet_prints_port_host_and_browser_flag(
    tmp_path: Path, config_body: str, expected: list[str]
) -> None:
    """Pin the launcher-app contract: three whitespace-separated fields.

    ``Get-ConfiguredEndpoint`` splits the last stdout line into exactly three
    fields and compares the third against the literal ``True``. A field count
    or a spelling that drifts here sends the launcher to its defaults, which
    is a healthy app probed on the wrong port.
    """
    (tmp_path / "config.toml").write_text(config_body, encoding="utf-8")
    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(
        filter(None, [str(REPO_ROOT), environment.get("PYTHONPATH")])
    )
    environment[STATE_DIR_ENV_VAR] = str(tmp_path)

    result = subprocess.run(
        [sys.executable, "-c", _endpoint_probe_script()],
        cwd=REPO_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines()[-1].split() == expected


WINDOWS_POWERSHELL = (
    Path(os.environ.get("SystemRoot", r"C:\Windows"))
    / "System32"
    / "WindowsPowerShell"
    / "v1.0"
    / "powershell.exe"
)

# Dot-sources the real Get-ConfiguredEndpoint out of launcher.ps1 and calls it,
# under the same $ErrorActionPreference = 'Stop' the launcher sets at line 29.
# The two bugs this guards against were both invisible to a Python-side
# subprocess test and both only appear in a real 5.1 process: 5.1 drops the
# double quotes inside a native command's argument, and it turns that
# command's redirected stderr into a terminating error while the preference is
# Stop.
_DRIVER = """
$ErrorActionPreference = 'Stop'
$InstallRoot = $args[0]
$DefaultPort = 8050
$DefaultHost = '127.0.0.1'
$ast = [System.Management.Automation.Language.Parser]::ParseFile($args[1], [ref]$null, [ref]$null)
$snippet = $ast.FindAll({
    param($n) $n -is [System.Management.Automation.Language.AssignmentStatementAst] -and
        $n.Left.Extent.Text -eq '$EndpointProbeSnippet' }, $true)[0]
Invoke-Expression $snippet.Extent.Text
$function = $ast.FindAll({
    param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and
        $n.Name -eq 'Get-ConfiguredEndpoint' }, $true)[0]
Invoke-Expression $function.Extent.Text
$result = Get-ConfiguredEndpoint
"$($result.Port) $($result.Host) $($result.OpenBrowser)"
"""


def _windows_powershell_endpoint(tmp_path: Path, config_body: str) -> str:
    r"""Build an install root around this venv and return the parsed endpoint.

    The junction is what lets the launcher's own
    ``versions\<tag>\.venv\Scripts\python.exe`` path reach a working
    interpreter; a copied ``python.exe`` would be a venv trampoline with no
    ``pyvenv.cfg`` above it.
    """
    root = tmp_path / "install-root"
    (root / "versions" / "dev").mkdir(parents=True)
    (root / "config.toml").write_text(config_body, encoding="utf-8")
    (root / "install.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "tag": "dev",
                "sha": "0" * 40,
                "commit_date": "2026-01-01",
                "update_policy": "pinned",
                "pinned_tag": "dev",
            }
        ),
        encoding="utf-8",
    )
    _link_this_venv(root / "versions" / "dev" / ".venv")

    output = _run_under_windows_powershell(tmp_path, _DRIVER, root)
    return output.strip().splitlines()[-1].strip()


def _link_this_venv(link: Path) -> None:
    """Make ``link`` a junction to the venv running the tests, or skip."""
    venv = Path(sys.executable).parent.parent
    if not (venv / "pyvenv.cfg").is_file():
        pytest.skip("not running from a virtual environment")
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(venv)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.skip(f"cannot create a directory junction: {result.stderr.strip()}")


def _run_under_windows_powershell(
    tmp_path: Path,
    driver: str,
    root: Path,
    environment: dict[str, str] | None = None,
) -> str:
    """Run a driver script under Windows PowerShell 5.1 and return its stdout.

    The driver receives the install root and the path of ``launcher.ps1`` as
    its two arguments. ``environment`` replaces the one 5.1 would inherit.
    """
    result = _windows_powershell(
        tmp_path,
        driver,
        [str(root), str(REPO_ROOT / "scripts" / "launcher.ps1")],
        environment,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def _windows_powershell(
    tmp_path: Path,
    driver: str,
    arguments: list[str],
    environment: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a driver script under Windows PowerShell 5.1 with ``arguments``.

    ``PSModulePath`` is left out of its environment, so 5.1 uses its own
    modules, as it does from the desktop shortcut. Tests started from
    PowerShell 7 would otherwise hand 5.1 that shell's module folder, and the
    Archive 1.2.7 in it (seen 2026-12-21) fails on every zip under 5.1.
    """
    driver_path = tmp_path / "driver.ps1"
    driver_path.write_text(driver, encoding="utf-8")
    inherited = os.environ if environment is None else environment
    return subprocess.run(
        [
            str(WINDOWS_POWERSHELL),
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(driver_path),
            *arguments,
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        env={
            name: value
            for name, value in inherited.items()
            if name.upper() != "PSMODULEPATH"
        },
    )


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
@pytest.mark.parametrize(
    ("case", "config_body", "expected"),
    [
        (
            "knob off",
            "port = 8137\nopen_browser_on_launch = false\n",
            "8137 127.0.0.1 False",
        ),
        (
            "knob on",
            "port = 8137\nopen_browser_on_launch = true\n",
            "8137 127.0.0.1 True",
        ),
        ("key absent", "port = 8137\n", "8137 127.0.0.1 True"),
        # An unknown key makes the loader log a warning to stderr. Under
        # `$ErrorActionPreference = 'Stop'` that used to abort the capture, so
        # a single typo cost the configured port as well as the flag.
        (
            "unknown key",
            "port = 8137\nopen_browser_on_launch = false\nnot_a_key = 1\n",
            "8137 127.0.0.1 False",
        ),
        # Only an unreadable config may reach the fallback.
        ("unparseable", "port = \n", "8050 127.0.0.1 True"),
    ],
)
def test_get_configured_endpoint_under_windows_powershell(
    tmp_path: Path, case: str, config_body: str, expected: str
) -> None:
    """Exercise the launcher's endpoint probe in the shell the shortcut runs.

    ``install.ps1`` points the desktop shortcut at Windows PowerShell 5.1, and
    every gate in this repository runs under Python. Two 5.1-only defects in
    this one function reached ``main`` unseen, both of which sent every launch
    to the fallback defaults and would have killed a healthy app on a
    non-default port. ``windows-latest`` ships 5.1, so CI can hold the line.
    """
    if not WINDOWS_POWERSHELL.is_file():
        pytest.skip(f"{WINDOWS_POWERSHELL} not found")

    assert _windows_powershell_endpoint(tmp_path, config_body) == expected, case


# Dot-sources the real Start-AppVersion and Show-AppFailure out of launcher.ps1,
# starts the stand-in app through the first, and prints what the second sends
# to the host as code points, one line per host line. The text itself cannot
# cross the pipe: 5.1 encodes piped output in the console's code page (437,
# measured on 2026-10-12), which turned a CJK character into a question mark.
# The two lines ahead of the tail say whether the start threw, and what the
# launcher's own PYTHONIOENCODING is once Start-AppVersion is done.
_START_AND_SHOW_DRIVER = """
$ErrorActionPreference = 'Stop'
$InstallRoot = $args[0]
$ast = [System.Management.Automation.Language.Parser]::ParseFile($args[1], [ref]$null, [ref]$null)
foreach ($name in 'Start-AppVersion', 'Show-AppFailure') {
    $function = $ast.FindAll({
        param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and
            $n.Name -eq $name }, $true)[0]
    Invoke-Expression $function.Extent.Text
}
$started = 'started'
try {
    $process = Start-AppVersion (Join-Path (Join-Path $InstallRoot 'versions') 'dev') 'token'
    $process.WaitForExit()
} catch {
    $started = 'start failed'
}
$started
if (Test-Path Env:PYTHONIOENCODING) { "PYTHONIOENCODING=$env:PYTHONIOENCODING" } else { 'PYTHONIOENCODING unset' }
Show-AppFailure 'the dashboard failed to start (exited).' 6>&1 | ForEach-Object {
    (([string]$_).ToCharArray() | ForEach-Object { '{0:X4}' -f [int]$_ }) -join ' '
}
"""

# What a launcher can inherit that chooses the encoding of Python's standard
# streams in place of the interpreter's default.
_INHERITED_STREAM_SETTINGS = [
    pytest.param({}, id="no override"),
    pytest.param({"PYTHONIOENCODING": "cp1252"}, id="PYTHONIOENCODING=cp1252"),
    pytest.param({"PYTHONUTF8": "0"}, id="PYTHONUTF8=0"),
]


def _start_and_show(tmp_path: Path, root: Path, inherited: dict[str, str]) -> list[str]:
    """Run the start-and-show driver with only ``inherited`` set, and decode it.

    The session running the tests may carry either variable itself, so both
    are dropped before ``inherited`` is applied.
    """
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in {"PYTHONIOENCODING", "PYTHONUTF8"}
    }
    environment.update(inherited)
    output = _run_under_windows_powershell(
        tmp_path, _START_AND_SHOW_DRIVER, root, environment
    )
    started, launcher_setting, *shown = output.splitlines()
    return [
        started,
        launcher_setting,
        *("".join(chr(int(code, 16)) for code in line.split()) for line in shown),
    ]


def _launcher_setting(inherited: dict[str, str]) -> str:
    """Spell the driver's report of the launcher's own ``PYTHONIOENCODING``."""
    if "PYTHONIOENCODING" in inherited:
        return f"PYTHONIOENCODING={inherited['PYTHONIOENCODING']}"
    return "PYTHONIOENCODING unset"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
@pytest.mark.parametrize("inherited", _INHERITED_STREAM_SETTINGS)
def test_failure_tail_shows_what_the_app_wrote(
    tmp_path: Path, inherited: dict[str, str]
) -> None:
    """Hold the launcher's writer and its reader to one encoding.

    The launcher redirects the app's stderr to a file and prints its last 15
    lines when a start fails. Read with no encoding named, 5.1 took that file
    for the Windows code page, which stopped being true when Python 3.15 made
    UTF-8 the default: an accented letter in a path came out as two wrong
    characters. Reading it as UTF-8 was half a fix, because a
    ``PYTHONIOENCODING`` or a ``PYTHONUTF8=0`` that the launcher inherits puts
    the code page back. So the stand-in app here is started by the real
    ``Start-AppVersion`` and read back by the real ``Show-AppFailure``, under
    each of those settings, and the launcher's own setting must come out of
    the start unchanged.
    """
    if not WINDOWS_POWERSHELL.is_file():
        pytest.skip(f"{WINDOWS_POWERSHELL} not found")

    root = tmp_path / "install-root"
    version = root / "versions" / "dev"
    (version / "source").mkdir(parents=True)
    _link_this_venv(version / ".venv")
    lines = [
        f"line {number}: File: C:/Users/Zoë/config.toml 次" for number in range(20)
    ]
    text = "\n".join(lines) + "\n"
    (version / "source" / "app.py").write_text(
        f"import sys\nsys.stderr.write({ascii(text)})\n", encoding="utf-8"
    )

    started, launcher_setting, *shown = _start_and_show(tmp_path, root, inherited)

    assert started == "started"
    assert launcher_setting == _launcher_setting(inherited)
    assert shown[0] == "WARNING: the dashboard failed to start (exited)."
    assert shown[2:-1] == lines[-15:]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
@pytest.mark.parametrize("inherited", _INHERITED_STREAM_SETTINGS)
def test_a_failed_start_leaves_the_launcher_setting_alone(
    tmp_path: Path, inherited: dict[str, str]
) -> None:
    """A start that throws must not leave the launcher's environment pinned.

    ``Start-AppVersion`` sets the stream encoding for the app alone. Whatever
    the launcher starts next, such as the previous version after a failed
    update, must see what the launcher itself inherited.
    """
    if not WINDOWS_POWERSHELL.is_file():
        pytest.skip(f"{WINDOWS_POWERSHELL} not found")

    root = tmp_path / "install-root"
    scripts = root / "versions" / "dev" / ".venv" / "Scripts"
    scripts.mkdir(parents=True)
    # Present, so the launcher gets as far as starting it, and not a program,
    # so the start throws after the environment is set.
    (scripts / "python.exe").write_text("not a program", encoding="utf-8")

    started, launcher_setting, *_ = _start_and_show(tmp_path, root, inherited)

    assert started == "start failed"
    assert launcher_setting == _launcher_setting(inherited)


INSTALL_SCRIPT = REPO_ROOT / "install.ps1"

# Runs the real install.ps1 end to end, with no network and no shortcut. A
# function in the caller's scope shadows a cmdlet of the same name for the
# script it runs, so these stand in for the two download cmdlets and for the
# shortcut's COM object. The uv and python the install runs are stub programs.
# A shadow also reaches the modules the script loads, and the Archive module
# calls New-Object as it loads, so that shadow passes every other call on.
_INSTALL_DRIVER = """
$TestFixtures = $args[2]
function Invoke-WebRequest {
    param([string]$Uri, [string]$OutFile, [switch]$UseBasicParsing, [int]$TimeoutSec)
    $source = Join-Path $TestFixtures ($Uri -split '/')[-1]
    if (-not (Test-Path -LiteralPath $source)) { throw "unexpected download: $Uri" }
    if ($OutFile) { Copy-Item -LiteralPath $source -Destination $OutFile; return }
    [pscustomobject]@{ Content = [System.IO.File]::ReadAllBytes($source) }
}
function Invoke-RestMethod { throw 'unexpected request' }
# The Desktop is the real one of whoever runs the tests.
function New-Object {
    if ($args -contains 'WScript.Shell') { throw 'the test writes no desktop shortcut' }
    Microsoft.PowerShell.Utility\\New-Object @args
}
<shadows>
try {
    & $args[1] -LatestTag $args[3] -InstallRoot $args[0]
    exit $LASTEXITCODE
} catch {
    Write-Host "TEST: uncaught error: $($_.Exception.Message)"
    exit 99
}
"""

_TAG = "v2026.01.01"
_SHA = "0123456789abcdef" * 2 + "01234567"
_UV_VERSION = "0.0.0"


@pytest.fixture(scope="module")
def stub_programs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Build two console programs that ignore their arguments and exit 0 or 1.

    The installer runs ``uv.exe`` and the venv's ``python.exe`` as native
    commands and reads only their exit codes, so a stub must be a real
    program; a script would not run under those names.
    """
    if not WINDOWS_POWERSHELL.is_file():
        pytest.skip(f"{WINDOWS_POWERSHELL} not found")
    folder = tmp_path_factory.mktemp("stubs")
    programs = {f"exit{code}": folder / f"exit{code}.exe" for code in (0, 1)}
    build = "; ".join(
        f"Add-Type -OutputType ConsoleApplication -OutputAssembly '{path}'"
        f" -TypeDefinition 'public static class {name}"
        f" {{ public static int Main() {{ return {name[-1]}; }} }}'"
        for name, path in programs.items()
    )
    subprocess.run(
        [str(WINDOWS_POWERSHELL), "-NoProfile", "-Command", build],
        check=True,
        capture_output=True,
        timeout=120,
    )
    return programs


def _release_fixtures(tmp_path: Path, stubs: dict[str, Path]) -> Path:
    """Write the ``release.json`` and zip that the fake downloads serve.

    The zip ships a stub as its venv's ``python.exe``, which is what answers
    the config check.
    """
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    release = {
        "schema_version": 1,
        "tag": _TAG,
        "sha": _SHA,
        "commit_date": "2026-01-01",
        "uv_version": _UV_VERSION,
        "source_asset": "csd.zip",
    }
    (fixtures / "release.json").write_text(json.dumps(release), encoding="utf-8")
    top = f"Corporate-Serf-Dashboard-{_TAG}/"
    with zipfile.ZipFile(fixtures / "csd.zip", "w") as archive:
        archive.writestr(top + "version.txt", f"sha: {_SHA}\n")
        archive.writestr(top + "scripts/launch_bootstrap.ps1", "# stand-in\n")
        archive.write(stubs["exit0"], top + ".venv/Scripts/python.exe")
    return fixtures


def _install_root(tmp_path: Path, stubs: dict[str, Path]) -> Path:
    """Lay out a root that already holds uv, so nothing downloads it."""
    root = tmp_path / "install-root"
    (root / "uv" / _UV_VERSION).mkdir(parents=True)
    shutil.copyfile(stubs["exit0"], root / "uv" / _UV_VERSION / "uv.exe")
    return root


def _run_install(
    tmp_path: Path, root: Path, fixtures: Path, *, shadows: str = ""
) -> subprocess.CompletedProcess[str]:
    """Run the real ``install.ps1 -LatestTag`` against the fake release.

    ``shadows`` adds functions that stand in for more cmdlets.
    """
    driver = _INSTALL_DRIVER.replace("<shadows>", shadows)
    return _windows_powershell(
        tmp_path, driver, [str(root), str(INSTALL_SCRIPT), str(fixtures), _TAG]
    )


# Stands in for the shortcut's COM object, so a run that gets its shortcut
# writes none to the real Desktop. It prints what would have been saved.
_FAKE_SHORTCUT = r"""
function New-Object {
    if ($args -notcontains 'WScript.Shell') {
        return Microsoft.PowerShell.Utility\New-Object @args
    }
    [pscustomobject]@{} | Add-Member -PassThru ScriptMethod CreateShortcut {
        [pscustomobject]@{ TargetPath = ''; Arguments = ''; WorkingDirectory = '' } |
            Add-Member -PassThru ScriptMethod Save {
                Write-Host "TEST: shortcut to $($this.TargetPath) $($this.Arguments)"
            }
    }
}
"""


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
def test_an_install_without_a_shortcut_fails_until_it_is_run_again(
    tmp_path: Path, stub_programs: dict[str, Path]
) -> None:
    r"""A shortcut that can't be written stops the install with one clear line.

    A missing Desktop folder used to end the install in a raw error, in one
    case about an empty ``Path`` argument, with no word of the Desktop. The
    line says to run the installer again, so that has to finish the install
    and clear what the failed run left under ``tmp\``.
    """
    root = _install_root(tmp_path, stub_programs)
    fixtures = _release_fixtures(tmp_path, stub_programs)

    failed = _run_install(tmp_path, root, fixtures)

    assert failed.returncode == 1, failed.stdout + failed.stderr
    assert failed.stdout.splitlines()[-1] == (
        "ERROR: could not create the desktop shortcut (the test writes no desktop"
        " shortcut). Make sure your Desktop folder exists, then run the installer"
        " again."
    )

    retry = _run_install(tmp_path, root, fixtures, shadows=_FAKE_SHORTCUT)

    assert retry.returncode == 0, retry.stdout + retry.stderr
    lines = retry.stdout.splitlines()
    assert (
        f"TEST: shortcut to {WINDOWS_POWERSHELL} -NoProfile -ExecutionPolicy Bypass"
        f' -File "{root / "launch.ps1"}"'
    ).lower() in [line.lower() for line in lines], retry.stdout
    assert f"Installed Corporate Serf Dashboard {_TAG}." in lines
    assert not (root / "tmp").exists()


class _Reply(NamedTuple):
    """What the fake GitHub sends for one URL path.

    ``dropped`` announces the whole body, sends half of it, and closes the
    connection: a transfer that dies mid-download.
    """

    status: int
    body: bytes = b"{}"
    dropped: bool = False


class _ReplyHandler(BaseHTTPRequestHandler):
    """Answer a GET from the server's ``replies``; an unknown path is a 404."""

    def do_GET(self) -> None:
        assert isinstance(self.server, _FakeGitHub)
        reply = self.server.replies.get(self.path, _Reply(404))
        self.send_response(reply.status)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(reply.body)))
        self.end_headers()
        if reply.dropped:
            self.wfile.write(reply.body[: len(reply.body) // 2])
            self.wfile.flush()
            self.connection.shutdown(socket.SHUT_RDWR)
            self.close_connection = True
            return
        self.wfile.write(reply.body)

    def log_message(self, format: str, *args: object) -> None:
        """Keep the request log out of the test output."""


class _FakeGitHub(ThreadingHTTPServer):
    """A loopback HTTP server standing in for every host the scripts fetch from."""

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _ReplyHandler)
        self.replies: dict[str, _Reply] = {}
        self.url = f"http://127.0.0.1:{self.server_address[1]}"


@pytest.fixture
def fake_github() -> Iterator[_FakeGitHub]:
    """Serve ``replies`` on a free loopback port for the length of one test."""
    server = _FakeGitHub()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


_REPO = "MingoDynasty/Corporate-Serf-Dashboard"
_LATEST = f"/repos/{_REPO}/releases/latest"
_RAW_INSTALLER = f"/{_REPO}/{_TAG}/install.ps1"
_STAND_IN_INSTALLER = (
    b'param([string]$LatestTag)\nWrite-Host "TEST: the installer ran for $LatestTag"\n'
)

# Runs get.ps1 the way the one-liner does: through iex, in the caller's own
# scope, so whatever the shim leaves in that scope is still there afterwards.
# Its two GitHub hosts point at the fake server. The paths come in through
# the environment because the shim passes the caller's $args on to the
# installer, and a console's are empty.
_SHIM_DRIVER = """
$ErrorActionPreference = 'Continue'
$shim = [System.IO.File]::ReadAllText($env:CSD_TEST_SHIM)
foreach ($site in 'https://api.github.com', 'https://raw.githubusercontent.com') {
    if (-not $shim.Contains($site)) { throw "get.ps1 no longer fetches from $site" }
    $shim = $shim.Replace($site, $env:CSD_TEST_SERVER)
}
try {
    $shim | Invoke-Expression
} catch {
    Write-Host "TEST: uncaught error: $($_.Exception.Message)"
}
"TEST: preference $ErrorActionPreference"
"""


def _run_shim(tmp_path: Path, server: _FakeGitHub) -> list[str]:
    r"""Run ``get.ps1`` against ``server`` and return its output lines.

    ``%TEMP%`` is the test's, so the installer the shim writes lands there.
    """
    if not WINDOWS_POWERSHELL.is_file():
        pytest.skip(f"{WINDOWS_POWERSHELL} not found")
    temp = tmp_path / "temp"
    temp.mkdir(exist_ok=True)
    environment = os.environ.copy()
    environment.update(
        {
            "TEMP": str(temp),
            "TMP": str(temp),
            "CSD_TEST_SHIM": str(REPO_ROOT / "get.ps1"),
            "CSD_TEST_SERVER": server.url,
        }
    )
    result = _windows_powershell(tmp_path, _SHIM_DRIVER, [], environment)
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


_LATEST_REPLY = _Reply(200, json.dumps({"tag_name": _TAG}).encode())


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
@pytest.mark.parametrize(
    ("replies", "expected"),
    [
        pytest.param(
            {},
            "Corporate Serf Dashboard: the release is not ready yet -- try again"
            " shortly.",
            id="release not ready",
        ),
        pytest.param(
            {_LATEST: _LATEST_REPLY},
            "Corporate Serf Dashboard: the release is not ready yet -- try again"
            " shortly.",
            id="installer not ready",
        ),
        pytest.param(
            {_LATEST: _LATEST_REPLY, _RAW_INSTALLER: _Reply(200, _STAND_IN_INSTALLER)},
            f"TEST: the installer ran for {_TAG}",
            id="installer runs",
        ),
        pytest.param(
            {_LATEST: _Reply(500)},
            "Corporate Serf Dashboard: download incomplete or failed (HTTP 500).",
            id="fetch fails",
        ),
    ],
)
def test_the_shim_gives_the_console_its_preference_back(
    tmp_path: Path,
    fake_github: _FakeGitHub,
    replies: dict[str, _Reply],
    expected: str,
) -> None:
    """Every way out of ``get.ps1`` restores the caller's error preference.

    The one-liner runs the shim through iex in the user's own console, so the
    shim's ``$ErrorActionPreference = 'Stop'`` used to stay behind there. For
    the rest of that console session every error ended the command that hit
    it. The header forbids functions and ``exit``, so the shim restores the
    preference itself, on its ``return`` paths as much as at the end.
    """
    fake_github.replies.update(replies)

    lines = _run_shim(tmp_path, fake_github)

    assert expected in lines, lines
    assert lines[-1] == "TEST: preference Continue", lines


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
def test_an_error_the_shim_does_not_catch_gives_the_preference_back(
    tmp_path: Path, fake_github: _FakeGitHub
) -> None:
    r"""The preference comes back on the way out of an uncaught error too.

    A folder where the installer's temp file goes makes writing it throw.
    """
    fake_github.replies.update(
        {_LATEST: _LATEST_REPLY, _RAW_INSTALLER: _Reply(200, _STAND_IN_INSTALLER)}
    )
    (tmp_path / "temp" / f"csd-install-{_TAG}.ps1").mkdir(parents=True)

    lines = _run_shim(tmp_path, fake_github)

    assert lines[0].startswith("TEST: uncaught error: "), lines
    assert lines[-1] == "TEST: preference Continue", lines


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
@pytest.mark.parametrize(
    "replies",
    [
        pytest.param({_LATEST: _Reply(500)}, id="releases/latest"),
        pytest.param(
            {_LATEST: _LATEST_REPLY, _RAW_INSTALLER: _Reply(500)}, id="install.ps1"
        ),
    ],
)
def test_a_failed_shim_fetch_is_one_line(
    tmp_path: Path, fake_github: _FakeGitHub, replies: dict[str, _Reply]
) -> None:
    """A fetch that fails other than with a 404 says so in one line, with the status.

    The shim used to rethrow, and the console printed the error record, whose
    text is the response body: ``{}``, or GitHub's JSON error, with no status
    and no word of what failed.
    """
    fake_github.replies.update(replies)

    lines = _run_shim(tmp_path, fake_github)

    assert lines == [
        "Corporate Serf Dashboard: download incomplete or failed (HTTP 500).",
        "TEST: preference Continue",
    ]
    assert not list((tmp_path / "temp").iterdir())


_ASSET = f"/{_REPO}/releases/download/{_TAG}/csd.zip"
_ARCHIVE = f"/{_REPO}/archive/refs/tags/{_TAG}.zip"


def _release_zip() -> bytes:
    """Build a release zip whose stamp carries the release SHA."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        top = f"Corporate-Serf-Dashboard-{_TAG}/"
        archive.writestr(top + "version.txt", f"sha: {_SHA}\n")
        for number in range(20):
            archive.writestr(top + f"source/module{number}.py", "x = 1\n" * 200)
    return buffer.getvalue()


_RELEASE_ZIP = _release_zip()

# Defines every function of the script named by the driver's second argument,
# in the driver's own scope, the way the script itself would.
_DEFINE_FUNCTIONS = """
$ast = [System.Management.Automation.Language.Parser]::ParseFile($args[1], [ref]$null, [ref]$null)
foreach ($function in $ast.FindAll({
        param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)) {
    Invoke-Expression $function.Extent.Text
}
"""

# Stages the release through the real Install-ReleaseVersion of the script
# named by the second argument, downloading from the fake server named by the
# third. The fourth stands in for uv and fails, so a download that worked
# shows up as a failed sync.
_STAGING_DRIVER = f"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$InstallRoot = $args[0]
$Repo = '{_REPO}'
$DownloadBase = $args[2]
{_DEFINE_FUNCTIONS}
$release = [pscustomobject]@{{
    tag = '{_TAG}'; sha = '{_SHA}'; source_asset = 'csd.zip' }}
try {{
    Install-ReleaseVersion $release ([byte[]]@()) $args[3] | Out-Null
    'TEST: staged'
}} catch {{
    "TEST: failed: $($_.Exception.Message)"
}}
"""

# How each script reports a failed stage: the installer stops with an ERROR
# line, and the launcher throws for its update path to print.
_STAGING_SCRIPTS = [
    pytest.param(REPO_ROOT / "install.ps1", "ERROR: {}.", id="installer"),
    pytest.param(
        REPO_ROOT / "scripts" / "launcher.ps1", "TEST: failed: {}", id="launcher"
    ),
]


def _stage(
    tmp_path: Path, server: _FakeGitHub, script: Path, uv: Path
) -> tuple[Path, str]:
    """Stage the release with ``script`` and return the root and the output."""
    if not WINDOWS_POWERSHELL.is_file():
        pytest.skip(f"{WINDOWS_POWERSHELL} not found")
    root = tmp_path / "install-root"
    root.mkdir()
    result = _windows_powershell(
        tmp_path,
        _STAGING_DRIVER,
        [str(root), str(script), server.url, str(uv)],
    )
    return root, result.stdout


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
@pytest.mark.parametrize(("script", "line"), _STAGING_SCRIPTS)
@pytest.mark.parametrize(
    ("replies", "reason"),
    [
        pytest.param({_ASSET: _Reply(500)}, "HTTP 500", id="asset fails"),
        pytest.param({}, "HTTP 404", id="asset and archive missing"),
        pytest.param(
            {_ASSET: _Reply(200, _RELEASE_ZIP, dropped=True)},
            "End of Central Directory record could not be found",
            id="transfer dropped",
        ),
        pytest.param(
            {_ASSET: _Reply(200, _RELEASE_ZIP[: len(_RELEASE_ZIP) // 2])},
            "End of Central Directory record could not be found",
            id="zip cut short",
        ),
    ],
)
def test_a_failed_download_is_one_line(
    tmp_path: Path,
    fake_github: _FakeGitHub,
    stub_programs: dict[str, Path],
    script: Path,
    line: str,
    replies: dict[str, _Reply],
    reason: str,
) -> None:
    r"""A download or extraction that fails says so in one line, and keeps no zip.

    These failures used to reach the user as the error record, whose text is
    the response body for an HTTP error, or as a .NET constructor call for a
    zip that would not open. A dropped transfer is the second kind:
    ``Invoke-WebRequest -OutFile`` keeps the partial file without an error, so
    it fails only at extraction, and the partial zip stayed under ``tmp\``.
    """
    fake_github.replies.update(replies)

    root, output = _stage(tmp_path, fake_github, script, stub_programs["exit1"])

    assert output.splitlines() == [
        f"Downloading {_TAG} ...",
        line.format(f"download incomplete or failed ({reason})"),
    ]
    assert not (root / "tmp" / f"{_TAG}.zip").exists()
    assert not (root / "versions" / _TAG).exists()


# Behaves like Archive 1.2.6, a module PowerShell 7 has shipped, which Windows
# PowerShell 5.1 loads when PowerShell 7's module folder comes first in
# PSModulePath: on a zip that will not open, it writes the WindowsBase
# assembly to its output before it throws.
_NOISY_EXTRACTION = r"""
function Expand-Archive {
    param([string]$LiteralPath, [string]$DestinationPath)
    [System.Reflection.Assembly]::Load('WindowsBase,Version=4.0.0.0,Culture=neutral,PublicKeyToken=31bf3856ad364e35')
    Microsoft.PowerShell.Archive\Expand-Archive -LiteralPath $LiteralPath -DestinationPath $DestinationPath
}
"""


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
def test_a_zip_that_will_not_open_ends_the_install_in_one_line(
    tmp_path: Path, stub_programs: dict[str, Path]
) -> None:
    """Nothing the extraction writes follows the installer's ERROR line.

    ``Stop-Fatal`` exits from inside ``Install-ReleaseVersion``, whose output
    the installer collects for an assignment. The exit prints what was
    collected so far after the ERROR line: with Archive 1.2.6, a table of the
    WindowsBase assembly.
    """
    root = _install_root(tmp_path, stub_programs)
    fixtures = _release_fixtures(tmp_path, stub_programs)
    archive = fixtures / "csd.zip"
    archive.write_bytes(archive.read_bytes()[: archive.stat().st_size // 2])

    result = _run_install(tmp_path, root, fixtures, shadows=_NOISY_EXTRACTION)

    assert result.returncode == 1, result.stdout + result.stderr
    assert result.stdout.splitlines() == [
        f"Installing Corporate Serf Dashboard {_TAG} to {root}",
        f"Downloading {_TAG} ...",
        "ERROR: download incomplete or failed"
        " (End of Central Directory record could not be found).",
    ]
    assert not (root / "tmp" / f"{_TAG}.zip").exists()
    assert not (root / "install.json").exists()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
@pytest.mark.parametrize(
    "script",
    [
        pytest.param(REPO_ROOT / "install.ps1", id="installer"),
        pytest.param(REPO_ROOT / "scripts" / "launcher.ps1", id="launcher"),
    ],
)
@pytest.mark.parametrize(
    "replies",
    [
        pytest.param({_ASSET: _Reply(200, _RELEASE_ZIP)}, id="asset"),
        pytest.param({_ARCHIVE: _Reply(200, _RELEASE_ZIP)}, id="archive fallback"),
    ],
)
def test_a_good_download_goes_on_to_the_sync(
    tmp_path: Path,
    fake_github: _FakeGitHub,
    stub_programs: dict[str, Path],
    script: Path,
    replies: dict[str, _Reply],
) -> None:
    """A download that works is extracted, checked, and handed to the sync."""
    fake_github.replies.update(replies)

    _, output = _stage(tmp_path, fake_github, script, stub_programs["exit1"])

    assert f"uv sync failed for {_TAG} (exit 1)" in output, output
    assert "download incomplete" not in output, output


# Runs the whole installer with no tag, so it looks up releases/latest itself,
# at the fake server named by the third argument.
_LOOKUP_DRIVER = r"""
$server = $args[2]
function Invoke-RestMethod {
    param([string]$Uri, [switch]$UseBasicParsing, [int]$TimeoutSec)
    $api = 'https://api.github.com'
    if (-not $Uri.StartsWith("$api/")) { throw "unexpected request: $Uri" }
    Microsoft.PowerShell.Utility\Invoke-RestMethod -UseBasicParsing `
        -TimeoutSec $TimeoutSec -Uri ($server + $Uri.Substring($api.Length))
}
& $args[1] -InstallRoot $args[0]
exit $LASTEXITCODE
"""


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 only")
def test_a_failed_release_lookup_is_one_line(
    tmp_path: Path, fake_github: _FakeGitHub
) -> None:
    """The installer's own ``releases/latest`` lookup fails in one line too.

    Run without a tag, the installer resolves the latest release itself. A
    404 there already had its line; anything else was rethrown, and the
    console printed the response body as the error.
    """
    if not WINDOWS_POWERSHELL.is_file():
        pytest.skip(f"{WINDOWS_POWERSHELL} not found")
    fake_github.replies[_LATEST] = _Reply(500)
    root = tmp_path / "install-root"

    result = _windows_powershell(
        tmp_path,
        _LOOKUP_DRIVER,
        [str(root), str(REPO_ROOT / "install.ps1"), fake_github.url],
    )

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "ERROR: download incomplete or failed (HTTP 500)."
    ]
    assert not root.exists()
