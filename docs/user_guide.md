# User Guide

The [README](../README.md) covers what Corporate Serf Dashboard is and how to install it.
This guide covers everything after that.

## Configuration

Two files sit side by side. `config.toml` holds boot settings and is yours to
edit:

- **Installed:** `%LOCALAPPDATA%\CorporateSerfDashboard\config.toml`, written on
  first install. Updates never touch it.
- **From source:** copy `example.toml` to `config.toml` in your checkout.

`example.toml` documents every setting (an installed copy keeps it at
`%LOCALAPPDATA%\CorporateSerfDashboard\versions\<tag>\example.toml`); three are worth knowing
about:

- `port` — change this if something else on your machine already uses 8050. The
  dashboard says so at startup rather than failing mysteriously.
- `host` — the address the dashboard listens on. The default, `127.0.0.1`,
  serves this machine only. Set it to `0.0.0.0` to also open the dashboard from
  a phone or another PC on your network, at `http://<this-machine's-IP>:8050/`.
  It has to be an IP address rather than a name, so `localhost` and an empty
  value are both refused with an error naming the setting.
  On Windows you will also need an inbound firewall rule for the port; a bind
  alone is not enough. **The dashboard has no login,** so anything that can
  reach that address can read your stats and change your settings — only do
  this on a network you trust.
- `open_browser_on_launch` — on by default. Set it to `false` and the desktop
  shortcut stops opening a browser tab every time you start the dashboard,
  which is what you want if you keep its tab somewhere and would rather switch
  to it yourself. The console window still prints the address. This one is
  read by the shortcut, not by the app, so running from a source checkout
  never opens a browser either way. With the setting off, double-clicking the
  shortcut while the dashboard is already running prints the address and closes
  again, so nothing visible happens — switch to the tab you already have.

Everything else you might want to change lives on the dashboard's own
**Settings** page: where your KovaaK's stats live, and who you are on the
leaderboards. The stats folder is usually filled in for you on the first start
— the dashboard finds it through Steam — so the page is mostly there for the
cases it could not, and for turning position lookups on. If you have
KovaaK's in more than one Steam library, the stats folder box suggests each one
it found, so picking the right copy is a click rather than a hunt through
Explorer. For the username and Steam ID, **Detect my accounts** checks the
Steam accounts on this machine against KovaaK's and fills in the one it can
prove is yours — or lists what it found, for you to choose from, when it
cannot be sure of exactly one. Nothing detected is kept until you press Save.

All of that detection is Windows-only. If you run the dashboard from source on
macOS or Linux, it fills in and suggests nothing, and **Detect my accounts** is
turned off. Type your stats folder and your username into the page yourself.

The page writes `data/settings.json`, the app-owned file beside `config.toml`
(installed: `%LOCALAPPDATA%\CorporateSerfDashboard\data\settings.json`). You
can write it by hand instead:

```json
{
  "schema_version": 1,
  "stats_dir": "S:/SteamLibrary/steamapps/common/FPSAimTrainer/FPSAimTrainer/stats",
  "kovaaks_username": "YourKovaaksName",
  "steam_id": ""
}
```

- `schema_version` — which format this file is in. Required, and it must be the
  whole number `1`. It is how a future version of the dashboard will know how to
  read a file this one wrote. A file without it, or with a key not listed here,
  is not used: the dashboard leaves it exactly as it is, starts with no settings
  configured, and says so on the Settings page. Saving from that page rewrites
  the file and keeps a copy of the old one beside it.
- `stats_dir` — the folder KovaaK's writes its run files into, usually
  `<Steam library>/steamapps/common/FPSAimTrainer/FPSAimTrainer/stats`. Without
  it the dashboard still starts, but it has no runs to show and says so on
  Home and on the Run History page. Left empty on purpose, it stays empty: the
  startup
  detection only fills the value in when it has never been set.
- `kovaaks_username` — enables the leaderboard position and percentile features.
  Leave it out and the dashboard makes no network requests on its own; see
  [What it talks to](#what-it-talks-to). `steam_id` is optional and makes player
  matching exact when usernames are ambiguous.

Edit this file only while the dashboard is stopped — it is read once per run.
Saving from the Settings page while it runs is fine; the page tells you when a
change needs a restart before it takes effect.

Two settings on that page are in neither file: the **Run notifications** switch,
which turns the new-run notification on or off, and the **Celebrations** choice,
which picks the personal best celebration's animation or turns it off. Both are
remembered by the browser rather than written to disk, apply the moment you
choose, and are not part of Save. A different browser, or one whose site data you
have cleared, starts with run notifications on and on Confetti.

## Run History

Run History's top row puts the selected scenario's stats beside its
personal best and its latest run. The **Playlist filter** sets the benchmark
context: Scenario Stats shows that benchmark's category and subcategory
above the scenario's total. Category disappears when the filter is empty, holds
an ordinary playlist, or has no grouping for the scenario.

The PB card shows the local record, its rank and the next rank's score, then
the leaderboard standing and the PB run's cm/360 and hit accuracy. The next
rank's figures are the benchmark table's own. Hover or focus the PB score
for its improvement over the previous best, the age for the exact time,
and the percentile for the position and when it was updated. **Refresh**
updates only the leaderboard standing. **Open run**, at the end of the first
line, opens the PB run where the chart is, and opens its session in the run
list with its row in view. If the list hasn't loaded that session, which is
likelier under **All scenarios**, only the run opens. A scenario with no local
runs reads "No local PB yet" and has no leaderboard lookup, even if KovaaK's
holds a record from another computer.

The latest-run card reports the selected scenario's latest run, so with
**Follow newly played scenario** on it shows each run as you play it, and
while you look another scenario up it shows when that one was last played
and how the run went. Its **Session** line adds up the scenario's runs in that
session, such as "11 min in 6 runs", even if you played something else in
between. Hover or focus it to see which session. With
**Follow newly played scenario** off, a run on another scenario doesn't reach
the card: the run's toast links to it, and the run list's **All scenarios**
view lists it.

Under the score, the card compares the run with your typical score as it
stood when the run's session began, such as "3.6% above typical at session
start", then with the PB it was chasing. Every run of a session is measured
against that same value, so it can differ from the **Typical score** card,
which moves with every run. Hover or focus the phrase to see the value. A
clock after it means that value wasn't recent when the session began. A
scenario needs a typical score before the session for the phrase to show,
and a new PB shows how far it beat your previous best instead.

The card's run is also highlighted in the run list and circled on the chart.
Choosing another scenario through **Selected scenario** or a scenario name in
the list moves all three to that scenario's latest run. The chart keeps its
range, so an older run can be highlighted in the list while outside the
chart. Choosing a scenario doesn't scroll or open rows in the list.

The run list's **Columns** menu can also add **Shots Fired**, **Reloads**,
**FOV** and **Avg FPS**, each off to start, and the list widens to fit the
columns you turn on.

### Opening a run

Click a run in the run list, or a run's point or gold star on the chart, to
open it where the chart was. Enter or Space on a focused run row opens it
too, and the PB card's **Open run** opens the PB run. The list stays beside
it, so a click on another run switches to that one. **Close**, or Esc,
brings the chart back as you left it, with its zoom and hidden traces, and
puts focus back on the row or the button you opened it from. Esc is left
alone while you type in a field or a menu or dialog is open. Choosing another
scenario closes the run, the browser's Back leaves the page, and a reload
shows the chart.

The run is measured against its typical runs: up to 20 runs before its
session, the ones behind your typical score when that session began, named
in the line under the score. Each tile shows the run's figure over its
typical and the difference, green when better and red when worse; hover the
typical to see how many runs it rests on. A run from before the scenario had
a typical score shows its own figures alone, and the line says why.

**By Bot** appears when the run's kills name two bots or more. Where bots
come back many times, as on Popcorn, it shows each bot's kills, time per kill
and accuracy. Where each bot is killed once and the score is a completion
time, as on Air, it shows each bot's time, the run's split. Anywhere else
each bot is killed once and it shows accuracy alone, because the app can't
tell whether a bot's time would be a split or a phase's fixed length. A
kill's time runs from the kill before it, so it
includes finding the bot. Click a column's header, or press Enter on it, to
sort ascending, a second time descending, and a third time back to the
starting order; empty cells stay last. A run that was paused, or whose file
has no start time or has times out of order, shows no times, and a line under
the table's description says which.

**Settings** shows eleven settings on every run, and one that differs from
what your typical runs mostly used is tinted, with that value under it.
**Everything Recorded**, closed at the bottom, holds every field the game
wrote, grouped by kind, with the weapon rows and the kill table. It stays
open while you click from run to run.

The run's file is read each time it opens. A run whose stats file was moved
or deleted since the app started says its file couldn't be read.

### Fit to most runs

One far lower run, usually one of your first on a scenario, can stretch the
chart until all the others sit in a thin band. In **Chart options**, the
**Fit to most runs** switch, off to start, leaves that run below the view when
doing so narrows the range of scores shown by at least 15%. With more than 100
runs on the chart, up to the lowest 1% can go, rounded up.

A note under the chart says how many runs are below it, and an arrow at the
bottom edge marks each one. Hover an arrow to see the run, or click it to open
the run. Double-click the chart to see every run, and double-click again to go
back.

Your newest 20 runs, your PB, the score threshold and the typical score with
its bands always stay in view, so some stretched charts stay as they are. If a
band reaches down to your early runs, **Last 50 runs** can help where the
switch can't. A rank line under the view goes out with the run, unless **Show
all ranks** is on. The switch works on **Score vs Run** and **Score vs Time**.
It moves nothing but the view: no run, score or file changes.

### Accuracy targets

In **Chart options**, the **Accuracy targets** switch, off to start, writes
beside each rank line, in the chart's right margin, an estimate of the hit
accuracy that rank needs, such as 39.2% beside Saffron (2350). It needs
**Rank thresholds** on and a benchmark in the **Playlist filter**, and works
on every chart mode.

A target assumes you hold the fire button for the whole run, as on tracking.
The app works it out from your own runs since the scenario was last updated:
each run's score over its accuracy is what it would have scored at 100%,
and once at least 5 runs agree on that within 2%, their median divides each
rank's threshold. Figures are rounded up to a tenth. A run that fires fewer
shots than usual needs a little more accuracy than its target, so a run can
clear a target and still miss the rank.

When the chart draws rank lines but no target, a note under the chart says
why: the scenario is scored by completion time, it needs at least 5 runs (or
5 since it was last updated), your scores don't follow your accuracy closely
enough, as on most click scenarios, or every rank shown is estimated above
100%.

### Typical score

Scenario Stats leads with your typical score: the median of this scenario's
last 20 runs, or all of its runs if you have fewer, regardless of age. It
needs at least 10 runs across 2 or more sessions, or 20 in one session.
Before that it reads "Too few runs"; with no local runs, "No runs yet".
Hover or focus the number to see its supporting runs, sessions, dates and
both bands; the help icon explains the figure.

**Total** adds up every run of the scenario, not only the runs behind the
typical score, such as "3 hr 8 min in 188 runs". The time is the runs' own:
it leaves out pauses, restarts, freeplay and the breaks between runs, so it is
less than the time you spent on the scenario. Some old stats files don't
record how long the run took. A total that holds one reads "at least", or
"unknown time" when less than a minute is recorded, and its hover says how
many there are. A session's length in the run list is a different figure,
which includes pauses and breaks.

A dimmed number means fewer than 10 supporting runs are from the last
30 days, so it may be out of date. Whenever any supporting runs are older,
the first line says how many are recent, including over an undimmed value.
Every sensitivity, scenario version and warm-up run counts. A version that
changes the scoring scale can therefore mix older and newer scales until
its runs leave the last 20.

The chart draws the same figure on **Score vs Run** and **Score vs Time**.
The darker band holds the middle 50% of the supporting scores and the lighter
band the middle 80%; narrower bands mean more consistent scores. In
**Chart options**, the **Typical score**, **Middle 50%** and **Middle 80%**
switches start on, remember their choices independently, and change only
the chart. **Score vs Sensitivity** shows none of these metrics.

On **Score vs Run**, each point shows how recent its value was at that run.
On **Score vs Time**, a value holds until the next run and fades when its
support ages out. The line ends at the newest run, while the card checks
recency as of now, so a dimmed card can sit beside a full-strength last point.
The card updates at least every 30 seconds. A lone known value is still
marked on either chart. The run list's **Median and best** describes just
one row's runs and has no typical-score minimum.

### Scenario notes

Each scenario can hold one note of your own, such as a reminder about
technique, and Run History shows it after the scenario selectors and before
the three score cards whenever the scenario is selected, with how long ago
you last edited it.
Click **Add a scenario note**, or **Edit** on a note, type, and click
**Save**. **Cancel** puts the saved text back, and Ctrl+Z undoes while you
type. Saving the note empty deletes it. A note holds up to 2,000 characters.
One longer than the card scrolls inside it, with a scrollbar at its right
edge, and its bottom line fades until you reach the end.
Escape does nothing in the text box, so a stray press can't lose your text.

While a note has changes you haven't saved:

- **Follow newly played scenario** waits. A run you play still shows its
  toast, the page stays on the note, and the line under **Save** names the
  run's scenario. **Save**, **Cancel**, or undoing your changes then shows
  it. Turning **Follow newly played scenario** off forgets the run.
- Choosing another scenario, a playlist in the **Playlist filter** that
  doesn't hold the scenario, a scenario's name in **All scenarios**, or a run
  toast's link asks first: **Keep editing**, **Discard** or **Save**. So do
  the navbar, the app's title, **Open scenario table**, and the browser's
  back and forward buttons. In that dialog, Escape means **Keep editing**.
- Reloading the page, closing the tab, or going to another site gets your
  browser's own "Leave site?" prompt.

Notes are saved on your PC under `data/scenario_notes/`, one small file per
scenario, and never leave it. If a note's file can't be read, its card shows
the problem and the file's path; **Edit** then **Save** replaces the file,
and the old one is kept beside it with `.corrupt` in its name. A note
belongs to the scenario's name, so a scenario KovaaK's renames starts with no
note.

## Playlists and Benchmarks

Benchmarks are playlists with rank data attached. The app ships with a bundled
benchmark library in `resources/benchmarks` — built with the help of
[Evxl.app](https://evxl.app)'s author by combining his benchmark rank data with
playlist data from the KovaaK's API — and loads all of it at startup. The most
popular benchmarks (Voltaic, Viscose) are visible by default; to enable any
other, turn on the **Show hidden** switch on the Playlists page and click the
playlist's eye icon — no file copying needed.

You can also import any playlist by share code: on the Playlists page, click
**Import** and enter the code, and the app fetches the playlist from the
KovaaK's API and saves it under `data/playlists`. Playlists imported this way
carry no rank data — the benchmark-rank overlays come only from the bundled
library.

A benchmark's scenario table has two more columns after PB Score. **Rank** is
the highest rank your personal best has reached on that scenario, or "No rank"
below the first one. **Next Rank** says how much your personal best has to
grow to reach the next rank: "+4.8% to Gold" means a personal best 4.8% higher
earns Gold. Hover the cell to see Gold's threshold and the points still
needed. Click the **Next Rank** header once to sort it ascending, and the
scenarios closest to ranking up come first. A scenario past its last rank
reads "Top rank", one you haven't played reads N/A, and both sort last. The
columns use the personal best from your stats folder, the one PB Score shows,
so they work without a KovaaK's username. A new personal best shows up in
them when you reopen the table.

Some scenarios are scored by completion time: the score is the time left on a
countdown when you finish the task, so a few points are a few seconds. On
those, a percentage of the score makes a real improvement look many times
smaller than it is, so the app measures by pace instead, which is how fast you
finish compared with your personal best. **Next Rank** then reads "+2.8%
faster to Lavender": finish 2.8% faster than your personal best and you earn
Lavender. On the Run History page, the **Score threshold percentage**
becomes a percentage of your personal best's pace, so the threshold line, the
check beside a run's score, and the latest-run card all judge by it, and the
card says "% of PB pace". A new personal best says how much faster you
finished.

The app works this out from the performance files KovaaK's writes next to
your stats files, so it can measure pace on a scenario once you have played it
on a current version of KovaaK's, and once your personal best is from the
scenario's current version. Until then, that scenario reads as every other
one does, in percent of your score.

Every scenario table also shows **Typical Score**, your typical score on that
scenario: the median of your last 20 runs, as the Scenario Stats card on Run
History shows it. Hover the cell for the runs behind it and their spread.
Until a scenario has enough runs it reads "Too few runs", and the hover says
how many it needs. On a benchmark's table, **Typical Rank** follows it: the
rank your typical score reaches and how far it is toward the next rank, such
as "Celadon · 7%". Click the **Typical Rank** header once to sort it
ascending, and your weakest scenarios on that benchmark come first, judged by
how you usually play rather than by your best run. Hover the cell to see how
much your typical score has to grow to reach the next rank.

A small clock after a typical value means fewer than 10 of the runs behind it
are from the last 30 days, so it may be out of date. The value is shown in a
lighter grey, still ranks, and still sorts with the others; its hover says
the same. Like PB Score, the typical columns are worked out when the table
opens, so a run you play shows up in them when you reopen the table.

A benchmark's scenario table also has Evxl's logo beside its title. It is a
link, and hovering it shows **View on Evxl**. It opens that benchmark on
[Evxl.app](https://evxl.app) in a new tab, where you can see what this app
doesn't show, such as your overall rank for the benchmark. With a Steam ID set
on the Settings page, the link goes straight to your own sheet. Without one,
it goes to a page where Evxl asks for your profile, and a few benchmarks that
Evxl can't open that way show no link until a Steam ID is set.

A benchmark's scenario table also shows how the benchmark's author grouped
its scenarios. Two narrow colored columns at the table's left edge mark each
category, such as Clicking or Tracking, and each subcategory within it, with
the group's name written up the side, as on the benchmark's own sheet. A
benchmark with one level of grouping has one column. Hover a colored cell to
read its group's name. Type a group's name in the filter box to list its
scenarios: "arm" on Viscose S2 Medium leaves its three Arm scenarios.

When you sort the table or type in the filter box, a group's rows no longer
sit together. The names up the side go, the colors stay, and each scenario
names its group on a second line instead, such as "Control Tracking · Arm".
Clear the sort and the filter box and the names come back. Both columns are
in the **Columns** menu, as **Category** and **Subcategory**. A playlist you
imported by share code has no groups, and neither do a few benchmarks whose
grouping data doesn't line up with their scenario list.

On the Run History page, the **Open scenario table** link beside the
**Playlist filter** label opens the scenario table of the playlist selected
there.

The list beside the chart has a switch at its top. **This scenario** lists the
selected scenario's runs by session, and **All scenarios** lists each session
whole: the scenarios you played in it, in order, each with its runs under it.
A session's run count, such as "7 of 47 runs", opens that session under
**All scenarios**, and a scenario's name there shows that scenario on the
chart.

**Expand all** and **Collapse all** also decide how sessions start in the
scenarios you select next. The browser remembers your choice for each of the
two views.

A star on a session row means a run in it set a new PB when it was played.
Under **This scenario**, only the selected scenario's runs count; under
**All scenarios**, any scenario's runs count. The star stays visible with
its session collapsed, and a later PB doesn't remove it.

Hover a run in the list to emphasize its dot or star on the chart. Hover a
chart dot or star to highlight one matching list row. Under **All scenarios**,
a collapsed Scenario row gets the outline instead of the Run row.
A collapsed Session uses its Session row in either view.
The temporary outline clears when you move away. Hover keeps the list's
scroll position and groups as they are, so a matching row outside the
visible list stays off-screen.

A chart dot or star's tooltip shows its full timestamp, score, named session
and sensitivity. **Score vs Run** also says how many newer runs of that
scenario came after it, such as "57 runs ago"; the newest says "Latest run".
This counts the whole imported history, independently of chart range and zoom.
The score matches the list's formatting.

The session name matches the list's Session row. Its "run 7 of 12" matches
the list's **#** column and counts only this scenario within the whole
session, including returning visits and runs outside the chart range.
In an ongoing session the total grows as more runs are imported.
A converted run's sensitivity includes its original game setting and DPI
in both the chart tooltip and the list's **Sensitivity** cell tooltip.
Accuracy is in the list; reaching an old run may require scrolling,
expanding its groups or loading older sessions.

A playlist's scenario table keeps its sort when you come back to it with the
browser's Back button, but opening the playlist fresh, from the Playlists page
or from that link, starts it in playlist order; to clear a sort, click a sorted
column's header until the table returns to that order.

On both tables, click a name to open it. A playlist's name opens its scenario
table, and a scenario's name opens that scenario on the Run History
page. Everything else in a row is text you can select and copy: double-click a
value, or drag across it. The exception is a benchmark's colored Category and
Subcategory cells, whose labels can't be selected. A name is a link, so to copy
one, start the drag beside its text and drag across it. Your browser's own
search, Ctrl+F, finds any row of either table and scrolls to it. After sorting,
search matches and text selections follow the order of the rows on screen.

The Playlists table and a playlist's scenario table each have a **Columns**
button. It opens a menu with one checkbox per column. Clear a checkbox to hide
that column, and check it to show the column again. The menu stays open while
you change several, and closes when you click outside it or press Escape. Your
choices are kept in this browser, and the scenario table's choices apply to
every playlist. The Playlist and Scenario columns are always shown.

Hiding a column changes only what you see. The filter box above the table
matches the columns on screen, so it no longer finds a hidden column's values.
If the table is sorted by a column you hide, that sort is dropped, and showing
the column again doesn't bring it back.

Two columns start hidden, for trying a KovaaK's API request by hand:
**Benchmark ID** on the Playlists table and **Leaderboard ID** on a scenario
table. Each shows the number KovaaK's uses for that benchmark, or for that
scenario's leaderboard. Double-click the number to select it. A playlist you
imported has no benchmark ID and reads N/A, and so does a scenario whose
leaderboard the app hasn't looked up yet.

## Leaderboards

Leaderboards shows what good play on a scenario looks like: the accuracy and the
sensitivity its top 100 players set their scores with. Pick any scenario in the
**Scenario** dropdown, played or not, by typing part of its name. It works
without a KovaaK's username.

- **The charts** count players. The line marks the median, and the two gray bands
  mark the middle 50% and the middle 80%, with their limits written at the edges.
  Hover a bar for its range and its count. Click a band's name over a chart to hide
  the band, and click it again to bring it back.
- **What accuracy tells you depends on the scenario.** On tracking it's nearly the
  score itself, so the chart shows how far the top is. On one-hit clicking, players
  with quite different accuracies reach the top, so a wide band means there is more
  than one way to play it.
- **"known for 73 of 100 players"** under a chart means that KovaaK's has no usable
  value for the rest. The table shows those as `N/A`.
- **The line beside the dropdown** says out of how many players, and how old the
  copy is. The app keeps a copy for a week. **Refresh** fetches a new one.
- **On a small leaderboard** the top 100 is most of its players, so read it as the
  field and not as the best of it.
- **A scenario that isn't in the list** is one whose leaderboard the app doesn't
  know yet. It knows the bundled benchmarks' scenarios. With a username set, it
  also learns the ones you've played.

## Troubleshooting

Each entry starts with what you see. The logs are the last one.

**The console says the dashboard failed to start, and the app error output includes "port 8050
is already in use".** Another program holds the port — a second copy of the dashboard is the usual
one; Steam uses 8080. Close that program, or set a different `port` in `config.toml` (see
[Configuration](#configuration)) and launch again.

**Home and the Run History page show no runs, and a card says "No KovaaK's stats folder was found".**
On Windows, Steam detection missed — KovaaK's installed somewhere unusual, or not yet. On macOS
and Linux the dashboard never looks, so expect this card until you set the folder yourself. Open
Settings: on Windows the stats folder box suggests each Steam library it found, and the folder is
normally `<Steam library>\steamapps\common\FPSAimTrainer\FPSAimTrainer\stats`. Save, and
restart the dashboard when the page says so.

**Position shows "set your KovaaK's username in Settings" instead of a number.** Position
lookups are off until the dashboard knows who you are. On the Settings page, **Detect my
accounts** fills in the account it can prove is yours, or lists what it found for you to pick
from; on macOS and Linux it is turned off, so type your username in. Then press Save. Leaving
the username empty is a supported choice: the dashboard then contacts KovaaK's only when you
ask it to, and the [Leaderboards](#leaderboards) page works without one.

**The console keeps printing "Still starting Corporate Serf Dashboard ... N seconds elapsed."**
The first start reads every run file in your stats folder before the page can open, and a large
folder on a slow disk takes a while. The launcher waits up to 120 seconds. If it gives up
("failed to start (timeout)"), launch again; if that keeps happening, report it with the launcher
logs (below).

**A card says "Your settings can't be read", and the Settings page says `settings.json` has no
`"schema_version"` line.** Installs made before `v2026.08.11.5` wrote their durable files without
a format stamp, and newer versions refuse to guess. Nothing was deleted or changed. The release
ships a converter that stamps all of them in one pass, and its order matters: **copy your `data`
folder somewhere safe**, close the dashboard, then run `scripts\stamp_schema_version.py` from the
installed version folder with its own `.venv\Scripts\python.exe` — the script's header carries the
exact command — and launch again. Seeing this message means the update half of that order has
already happened. Running it a second time changes nothing. Adding the `"schema_version": 1` line
by hand is a last resort: it skips the converter's validation and atomic writes, it fixes only
the file you edit, and the files under `data\playlists\` are machine-written rather than a
hand-edit surface.

**The browser did not open, or the console says a post-start step failed.** The dashboard is
running anyway. Open <http://localhost:8050/> yourself — the console's "Dashboard running at"
line names the exact address, including a configured port.

**Notifications sometimes do not appear.** Keep one tab of this app open at a time.
Extra tabs are crash-safe, but a new run's notification goes to whichever tab asks first.

**Where the logs are.** `%LOCALAPPDATA%\CorporateSerfDashboard\data\logs`. `debug.log` is the
app's own log; `launcher-app-stderr.log` and `launcher-app-stdout.log` are what the launcher
captured when the dashboard would not start. The Settings page shows this folder. Running from
source, it is `data\logs` in your checkout.

## What it talks to

The dashboard does not collect or send usage or crash analytics. Your runs, settings, and
caches stay on your PC unless you share a chart yourself. These are the outside services it
reaches, and what makes it reach them:

| When | What | Service |
|---|---|---|
| You run the [install one-liner](../README.md#install) | Fetches `get.ps1`, asks which release is the latest, then fetches that release's own `install.ps1` | GitHub |
| Every launch from the shortcut, unless the install is pinned | Asks whether a newer release exists | GitHub |
| Installing or updating | Asks which release is the latest, unless the installer was handed a tag; downloads the release zip, and, when they are not already present, uv, a Python build, and the app's packages | GitHub, Astral, PyPI |
| While running, only with a KovaaK's username set | Looks up your leaderboard position, percentile, and the player total; slowly fills the playlist percentile cache in the background (`percentile_warmup_enabled` in `config.toml` turns that off) | KovaaK's |
| You pick a scenario on Leaderboards, unless the app has a copy from the last week, or press **Refresh** there | Fetches the first 100 entries of that scenario's leaderboard, with or without a username. Opening the page fetches nothing | KovaaK's |
| You click **Detect my accounts** (Settings) or **Import** (Playlists) | Checks the Steam accounts on this machine against KovaaK's; fetches a playlist by share code, asking Evxl when KovaaK's has no record of it | KovaaK's, Evxl |
| You click **Share chart...** on a chart's toolbar and confirm | Uploads that chart, including the run data drawn in it, to create a sharing link | Plotly |

Services, not a firewall allowlist. A request that starts at a name like `github.com`,
`astral.sh`, or `pypi.org` is handed on to whatever delivery host that service uses, and those
hosts change: a release download redirects to GitHub's asset storage, and package and Python
downloads follow their own infrastructure. Allowing those names alone will not keep installs and
updates working.

With no KovaaK's username set, the running app makes no network requests on its own. A username
you clear in Settings stays in use until the app restarts. Requests to
KovaaK's identify themselves with the app's name, its version, and this repository's address.
The GitHub, Discord, Evxl, and **Report a bug** links in the app open in your browser; the app
itself does not contact those sites, and the Evxl logo on its link is a file the app ships. The
Evxl link's address includes your Steam ID when one is set, so that Evxl opens your own sheet.
Sharing a chart is per click and never automatic: the toolbar
button opens a confirmation naming Plotly Cloud, confirming opens Plotly Cloud in a new browser
tab, and the chart is handed over only once you are signed in there. **Download plot as a PNG**
beside it saves to your PC instead. Without a connection, the launcher starts the version you
already have, and a leaderboard position shows its cached value or says the lookup failed.

## Manual install

If you would rather not pipe a script from the internet, install from a release you have
inspected yourself:

1. Download the app zip (`Corporate-Serf-Dashboard-<tag>.zip`) from the
   [Releases page](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/releases/latest).
   Its SHA-256 digest is listed beside it, and `Get-FileHash <file>` in PowerShell prints the
   same digest for your copy. GitHub's own "Source code" downloads carry no digest.
2. Extract it and read `install.ps1` — it is the same installer the [one-liner](../README.md#install) runs.
3. Open PowerShell in the extracted folder and run:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

That explicit command is required: double-clicking a `.ps1` file deliberately does not execute it
on Windows. `-ExecutionPolicy Bypass` relaxes only the per-process default for this one script —
it does not, and cannot, override enterprise Group Policy or AppLocker. Home machines are the
audience here; on a machine someone else administers, ask them first.

<details>
<summary><strong>Rollback</strong> — go back to (and pin) an older release</summary>

Every release is kept and immutable, so going back is a matter of naming a tag.
Pick one from the
[Releases page](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/releases),
then paste this into PowerShell, editing the first line:

```powershell
$tag = 'v2026.07.19.4'
$installer = "$env:TEMP\csd-install-$tag.ps1"
Invoke-WebRequest -UseBasicParsing -OutFile $installer `
  -Uri "https://raw.githubusercontent.com/MingoDynasty/Corporate-Serf-Dashboard/$tag/install.ps1"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer -Tag $tag
Remove-Item $installer
```

Each release ships its own installer, so this deliberately fetches the one
belonging to the release you are rolling back to.

`-Tag` also **pins** the install: it stays on that version and stops
auto-updating. Without the pin, the next launch would immediately reinstall the
release you just rolled back from, making the rollback a no-op. To resume
automatic updates, run the [install one-liner](../README.md#install) again.

Releases published before the installer existed cannot be rolled back to;
`v2026.07.19.4` is the earliest that can.

Your settings set a later floor. Once `data/settings.json` has a
`"schema_version"` line, which every release from `v2026.08.11.5` on writes,
`v2026.08.11.5` is the earliest release that can read it. Releases from
`v2026.08.02.4` through `v2026.08.11.4` treat the file as empty and run without
your KovaaK's username and Steam ID. From `v2026.08.03` on, once a start
detects your stats folder, they also rewrite the file to hold only that
folder, and the username and Steam ID are lost. Until then the file is left as
it is. Releases before `v2026.08.02.4` never open
`settings.json` and leave it as it is; they read their settings from
`config.toml` instead.

Rolling back has a config floor too. Because `config.toml` is written once at
first install and never rewritten, a release that requires a line yours lacks
stops the install with a "cannot load config.toml" error. Installers from
`v2026.08.02.5` on write only `port`. Rolling back to `v2026.08.02.4` or older
also needs `stats_dir`, and rolling back to `v2026.07.20` or `v2026.07.19.4`
needs `polling_interval` and `sens_round_decimal_places` as well. Add the lines
your target needs, or delete `config.toml` so the older installer writes its
own, then re-run:

```toml
stats_dir = "C:/Program Files (x86)/Steam/steamapps/common/FPSAimTrainer/FPSAimTrainer/stats"
polling_interval = 1000
sens_round_decimal_places = 1
```

Use your own stats folder, the one the Settings page shows, with forward
slashes. Current releases no longer read `stats_dir` or
`sens_round_decimal_places` and log a warning about them, so remove those
lines once you update again.

</details>
