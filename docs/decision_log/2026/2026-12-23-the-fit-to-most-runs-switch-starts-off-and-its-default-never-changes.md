# 2026-12-23: The Fit To Most Runs Switch Starts Off And Its Default Never Changes

Status: Accepted

Chart options gains a Fit to most runs switch in a group of its own, off until
the player turns it on. While it is off the chart is exactly as it was, down to
what a zoom and a double-click do. The browser remembers the choice, and that
is why the default can't change in a later release.

**Ruling and delivery.** SA2 of the score axis fit proposal,
[#490](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/490),
ratified by the maintainer on 2026-12-23 at `51259696`: "I ratify all three".
Before that they had asked for "an option to always show the full chart, without
any data points cut off", and then, 2026-12-22: "keep the switch, but start it
off by default". Built in
[#495](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/495).
Current behavior is in
[run_history.md](../../specs/run_history.md#chart-options-panel). What it does
to the chart is
[SA4's entry](2026-12-23-the-score-axis-fit-hides-at-most-the-lowest-1-percent-and-never-a-band.md).

**The switch.** `dmc.Switch`, id `run-history-fit-to-most-runs-switch`,
`checked=False`, `persistence=True`, the panel's twelfth control. Its group,
**Score Axis**, comes after Overlays, because the switch draws nothing over the
chart. It is an input of the chart rebuild. Dash stores a remembered value with
the layout default it was saved against and drops it when that default changes,
so turning the switch on in a later release would override every player who had
chosen, as the
[Accuracy targets switch](2026-10-30-an-accuracy-targets-switch-in-chart-options-starts-off.md)
says of its own.

**Why off.** The chart answers two questions: how am I doing now, and how far
have I come. A fitted view serves the first by hiding part of the second, and
on the maintainer's stats the hidden run is usually early progress. So it is
the player's choice.

**Why a switch, when a player can zoom.** Every new run, scenario and chart
option draws a new figure, which drops the zoom.

**The cost.** Few players will find the switch on their own. The README's
Features and the [user guide](../../user_guide.md#fit-to-most-runs) are where
they can learn of it. A button on the chart, offered where a fit would help, was
turned down: it puts a permanent control on every stretched chart for players
who haven't asked. It can still follow if players miss the switch.

**Off is today's chart, and that was checked.** The maintainer asked, before
the build, how hard the feature would be to undo. The answer was one pull
request with no saved file, so one revert takes it all out, and nothing differs
while the switch is off. Against the commit before it, on the maintainer's
stats:

- The chart callback's JSON was byte for byte the same with the switch off on
  5,112 charts: 71 scenarios in the three modes, over nine ranges and four sets
  of options, with and without a benchmark. With it on it was the same on the
  4,626 that have no fit.
- The same random zooms, double-clicks, axis drags, toolbar buttons and legend
  clicks left the same ranges on both builds: 540 readings of 540, over 45
  charts. For 18 of them the switch was on, and the chart had no fit and was
  reached from one that did.

So the script writes plotly's record of the first view only on a chart that has
a fit, and unsets it on the next chart that has none. Restoring whatever the
fields held before would be wrong: they can already hold a fit's range.
