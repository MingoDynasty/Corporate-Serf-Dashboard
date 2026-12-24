# Corporate Serf Dashboard

Charts your KovaaK's history and each new run as you play, so you can see whether you're
improving, where you're weak, and what to train next.

[Install](#install) · [Features](#features) · [User guide](docs/user_guide.md) · [Troubleshooting](#troubleshooting)

The name of this app is in honor of [Corporate Serf](https://www.youtube.com/watch?v=a-MShVYe3kY).

[![Run History showing ww5t progress, typical score bands and session runs](docs/screenshots/run_history.png)](docs/screenshots/run_history.png)

Track your usual score across sessions, with individual runs and PBs for context.
Run History uses sanitized real ww5t history. Other scenarios and leaderboard counts
are sample data. Open an image for full-resolution detail.

## Features

- **Scenario plots**: every run of a scenario as Score vs Run, Score vs Time, or Score vs
  Sensitivity, with PB, score-threshold, and benchmark-rank overlays, and an optional estimate of
  the hit accuracy each rank needs.
- **Fit to most runs**: an optional score axis that leaves a far lower early run below the view,
  so the rest of the chart has more room.
- **Typical score**: your scenario's usual score and its spread on the chart, with older support
  faded and the current summary in Scenario Stats.
- **Run history**: a scenario's runs listed by session, with a check on each run that met your
  score threshold and a star on each new personal best, or each session whole across every scenario.
- **Run viewer**: click any run, in the list or on the chart, to measure it against your typical
  runs, bot by bot where it has several, with its settings and everything its stats file recorded.
- **Scenario notes**: your own note on each scenario, such as a reminder about technique, shown
  on Run History whenever the scenario is selected.
- **Run notifications**: a toast on every page when a new run is detected, with a link to its
  scenario on Run History.
- **Personal best celebration**: confetti, fireworks, cannons, or stars when a run beats your
  scenario best.
- **Leaderboard standing**: your global position and percentile per scenario, refreshed after a new
  personal best.
- **Leaderboards**: the accuracy and the sensitivity of any scenario's top 100 players, as charts
  and a table, with no KovaaK's username needed.
- **Playlist scenarios table**: every scenario in a playlist with position, percentile, and
  personal-best stats, plus each benchmark's categories and ranks; sort by percentile or by the gap
  to the next rank to pick what to train.
- **Benchmarks**: a bundled benchmark library, Voltaic and Viscose on by default, plus import of any
  playlist by share code; see [Playlists and Benchmarks](docs/user_guide.md#playlists-and-benchmarks).

See what's next in
[docs/roadmap.md](docs/roadmap.md).

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/playlists.png"><img src="docs/screenshots/playlists.png" width="360" alt="Playlists comparing benchmark coverage and leaderboard standing"></a>
<p>Compare benchmark coverage and standing to decide where to focus.</p>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/playlist_scenarios.png"><img src="docs/screenshots/playlist_scenarios.png" width="360" alt="Clicking scenario excerpt showing typical scores, PBs and next-rank targets"></a>
<p>Compare typical scores and PBs to choose your next target.</p>
</td>
</tr>
</table>

## Install

Windows only.

1. Paste this into PowerShell:

   ```powershell
   irm https://raw.githubusercontent.com/MingoDynasty/Corporate-Serf-Dashboard/main/get.ps1 | iex
   ```

2. Double-click the **Corporate Serf Dashboard** shortcut the installer put on your desktop. A
   console window opens, the dashboard starts, and your browser opens it at
   <http://localhost:8050/>. **Closing that console window stops the dashboard**.
   Double-clicking the shortcut while it is already running opens another browser tab.

3. On its first start the dashboard finds your KovaaK's stats folder through Steam. If it
   can't, a card on the Home page says so and sends you to Settings to set it.

4. The same page then offers to add your KovaaK's account, which turns on leaderboard
   positions and percentiles. You can skip it and add it in Settings later.

### Updates

Each launch checks for a new release and updates itself before starting. If that check fails,
for example because you're offline, it runs the version you already have.

### Other ways to install

If you'd rather not pipe a script from the internet, use
[Manual install](docs/user_guide.md#manual-install) instead. It also covers rolling back to an
older version.

Or [run from source](#run-from-source).

### Uninstall

Delete the `%LOCALAPPDATA%\CorporateSerfDashboard` folder and the desktop
shortcut. Apart from the installer script below, the install changed nothing else on your PC.

<details>
<summary>One loose end: the installer script left in <code>%TEMP%</code></summary>

The easy install downloads the installer to `%TEMP%\csd-install-<tag>.ps1` and
leaves it there. Windows clears `%TEMP%` eventually, but you can delete it yourself:

```powershell
Remove-Item "$env:TEMP\csd-install-*.ps1"
```

</details>

## What it talks to

The dashboard does not collect or send usage or crash analytics. Your runs, settings, and
caches stay on your PC unless you share a chart yourself. Three things reach the network:
installing and updating it, leaderboard lookups once a KovaaK's username is set, and the
actions you click (detecting your accounts, importing a playlist, picking a scenario on
Leaderboards, sharing a chart).
[What it talks to](docs/user_guide.md#what-it-talks-to) in the user guide lists every service
and what makes the app reach it.

## Troubleshooting

[Troubleshooting](docs/user_guide.md#troubleshooting) in the user guide lists problems by what
you see, such as a port already in use, a stats folder that was not found, a missing
leaderboard position, or a slow first start. An installed copy keeps its logs in
`%LOCALAPPDATA%\CorporateSerfDashboard\data\logs`; a source checkout keeps them in its own
`data\logs`.

## Found a bug?

The **Settings** page has a "Report a bug" link that opens the
form with your version already filled in, and shows the folder your logs are
in.

Or open an issue from the
[issue chooser](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/issues/new/choose).

## Configuration

Most settings live on the dashboard's own **Settings** page: where your KovaaK's stats live,
and who you are on the leaderboards. Boot settings such as `port` live in `config.toml`
(installed: `%LOCALAPPDATA%\CorporateSerfDashboard\config.toml`).
[Configuration](docs/user_guide.md#configuration) in the user guide covers both.

## Run From Source

Run from a git checkout if you want to help develop the app, or if you would rather manage the
toolchain yourself. You need git and [uv](https://docs.astral.sh/uv/):

```shell
git clone https://github.com/MingoDynasty/Corporate-Serf-Dashboard.git
cd Corporate-Serf-Dashboard
uv sync
```

Copy `example.toml` to `config.toml`, then start the app:

```shell
uv run python source/app.py
```

The app is installed and supported on Windows. Running it from source also works on macOS, for
development. The installer, shortcut, updater, stats folder detection, and **Detect my accounts**
are Windows-only. [Configuration](docs/user_guide.md#configuration) in the user guide covers what
to set yourself.

## Development

The app is Python + [Dash](https://dash.plotly.com/) (Plotly, Dash Mantine Components). See the
documentation in [docs/](docs/) and the
[screenshot refresh instructions](docs/screenshots/README.md).

This app is built with AI coding agents. Every change is reviewed and must pass the tests
and CI before it merges.

## License

Copyright (C) 2025-2026 MingoDynasty

Corporate Serf Dashboard is free software under the
[GNU Affero General Public License](LICENSE), version 3 or (at your option)
any later version. Derivatives stay free and open source on the same terms.
