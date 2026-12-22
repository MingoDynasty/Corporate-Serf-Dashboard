# Fit The Score Axis To Most Runs

Status: Proposed
Date: 2026-12-22

## TL;DR

A few low runs, usually a player's first attempts, can stretch the Run
History chart until recent runs sit squashed in a thin band. This proposal
adds a switch to Chart options, off to start, that fits the score axis to
most of the runs when that makes the chart at least a quarter shorter. The
chart then says how many runs are below the view, and marks each one with an
arrow that hovers and opens like a run point. No run, score or saved file
changes, and a player who leaves the switch off sees today's chart.

## Decisions needed

Three rulings, SA1 to SA3. Nothing is ratified. The maintainer set the
direction on 2026-12-22, after closing
[#480](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/480):
"it is mostly simply a chart problem". Each row quotes their lean where they
have given one. Everything else is author-owned, in [Design](#design), and
open to challenge too.

### SA1. What the fit may leave out of view

Status: open.

The material consequence: with the switch on, a chart can open with runs out
of view, and those runs are mostly early progress. On the maintainer's stats
the rule hides 10 runs, and 9 of them are among the first five they ever
played of that scenario.

**Recommendation: only runs far below the rest, only a few of them, and only
where it clearly helps.**

- **Far below:** more than 1.5 interquartile ranges under the first quartile
  of the plotted runs, and not just under the lowest run in view.
- **A few:** at least one run, and at most 10% of the plotted runs.
- **Clearly helps:** the chart gets at least 25% shorter.
- **Never:** the newest 20 plotted runs, the PB line, the score threshold
  line, or the nearest rank line under the runs in view.

On the maintainer's stats:

- **It acts on 6 of the 71 scenarios** they played in the last 90 days with
  10 runs or more. What is in view there spans 49% to 67% of what it did
  before. Ground Plaza Sparky V3 and B180T Voltaic Easy, which started this,
  halve.
- **The 10% limit turns one chart down:** waldoTS Intermediate, where 6 of 42
  runs would go. It is the chart with the most early low runs.
- **It is steady while playing.** In a simplified replay of the 2,709 runs of
  those 90 days, the fit switched on or off 18 times.
- **The newest 20 are the runs the typical score counts,** so every run
  behind the number on the card is in view. The other side of that: a stray
  low run holds the chart open until 20 more runs have been played.
- **Keeping the rank just passed costs some fits.** Those six scenarios have
  33 different rank ladders between them. On 25 the chart is still fitted. On
  the other 8, keeping that rank leaves too little gain, and the chart stays
  as it is today. Letting the line go would fit all 33, but would
  hide the rank the player has reached.

### SA2. A Fit to most runs switch, off to start

Status: open. The maintainer's lean, 2026-12-22: "keep the switch, but start
it off by default". Before that they had asked for "an option to always show
the full chart, without any data points cut off".

The material consequence: no chart changes until a player opts in, and few
players will find the switch on their own. The default can't change after
release. Dash drops a remembered choice when a later version draws another
default
([2026-10-30](../decision_log/2026/2026-10-30-an-accuracy-targets-switch-in-chart-options-starts-off.md)),
so changing it later would override every player who had chosen.

**Recommendation: a remembered switch in Chart options, off to start. Off is
today's chart, with nothing added.**

- **Why off.** The chart answers two questions: how am I doing now, and how
  far have I come. A fitted view serves the first by hiding part of the
  second, so it should be the player's choice.
- **Why a switch at all.** Today a player can zoom, but every new run,
  scenario and chart option drops the zoom.
- **If on to start,** the 6 charts above improve for everyone at once, and
  each opens with runs out of view that nobody asked it to hide.

### SA3. Runs below the view get a note, and arrows that answer a hover

Status: open. The maintainer, 2026-12-22, on hoverable arrows: "we'd have to
weigh the tradeoffs if it's worth it".

The choice is between a note alone, a note with plain arrows, and a note with
arrows that hover like a run point.

**Recommendation: the note and the hoverable arrows.**

- **What they give.** The player sees where the hidden runs are and what they
  scored without leaving the fitted view. They also keep the chart and the
  run list linked: without an arrow, hovering a hidden run's row would
  outline nothing on the chart.
- **The hover itself costs almost nothing.** Run points are recognized by a
  tag and their run ids
  ([`runHistoryHover.js`](../../assets/runHistoryHover.js)), and their hover
  reads its text from the point and not from its height. An arrow drawn as a
  chart series with the same tag, ids and text gets the same tooltip, the
  click that opens the run, and the list highlight.
- **The arrows are not free.** They must never count as scores, never show
  outside the fitted view, and never show for points the player has hidden.
  That is a few lines in one script, under [The arrows](#the-arrows).
- **If the note alone is chosen,** the player still learns how many runs are
  out of view and how to see them.

## Problem

### What the chart does today

The chart sets no range for its score axis, so plotly fits it to everything
drawn: the run points, both bands of the typical score, the PB line, the
score threshold line, and any rank lines. One low run sets the bottom for all
of them.

Zooming the x axis refits the score axis to the runs in view
([run_history.md](../specs/run_history.md#the-chart)), but any new figure
drops the zoom, so it has to be redone after every run.

"Last 100 runs" sounds recent and often isn't. On 60 of the 71 scenarios it
is the player's whole history, and on 31 so is "Last 50 runs".

### Two answers were tried and closed

- [#469](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/469)
  added "Last 12 months" and "Last 2 years" as ranges. Closed 2026-12-21: age
  is the wrong test.
- [#480](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/480)
  let a player exclude a run from the chart and the typical score. Closed
  2026-12-22: odd runs are too rare, and barely move a median. It added a
  saved file, and a second kind of run for every figure to account for.

### Verified facts

Measured on the maintainer's stats folder: 10,860 runs, the newest from
2026-12-12, which is the date the 90 days count back from. Figures come from
the app's own builder, with the threshold line where the app draws it,
time-scored scenarios included. A run counts as hidden only when its score is
under the drawn bottom edge. One established player's history says little
about others'.

- **Rules compared,** at the default range:

  | Rule | Scenarios fitted | Runs hidden | Switches in the replay |
  | --- | --- | --- | --- |
  | Every run under Q1 - 1.5 IQR, with no other test | 32 | 57 | not run |
  | The same, only when the chart gets 25% shorter | 7 | 20 | 17 |
  | As few of the lowest 10% as it takes to gain 25% | 26 | 102 | 43 |
  | Those of the lowest 10% under the widest gap in scores, for 25% | 12 | 36 | 27 |
  | **SA1's rule** | **6** | **10** | **18** |

  The first row leaves the threshold line out, and counts every run under the
  lowest one kept. The replay is simplified: it draws only the scores, the PB
  as it stood, and a threshold line at 95% of the PB's score, with no bands or
  ranks.

- **SA1's rule in each range:**

  | Chart | Scenarios fitted | Runs hidden |
  | --- | --- | --- |
  | Last 100 runs, Last 200 runs, All runs | 6 | 10 |
  | Last 50 runs | 10 | 15 |
  | Score vs Time, Last 90 days | 4 | 4 |
  | Score vs Time, All time | 6 | 10 |
  | Last 100 runs, one benchmark selected for each scenario | 3 | 5 |
  | The same, Show all ranks on | 2 | 4 |

- **Plotly remembers the wrong first view.** The graph starts as an empty
  placeholder, and plotly keeps that as the view its own double-click and
  "Reset axes" return to. Setting the axis's `_rangeInitial0`,
  `_rangeInitial1` and `_autorangeInitial` after each draw fixes both, and
  leaves "Autoscale" showing everything. Tested on the bundled plotly.js
  4.1.1.
- **The view changes under [What the player sees](#what-the-player-sees)**
  were each driven in a live prototype in headless Chromium: the legend
  sequence, the arrows left out of the zoom refit, and both notes together on
  a plot 287 px wide.

### Not checked

- Firefox, and another player's stats.
- **Point color** on the arrows.
- Two arrows at one place on Score vs Time. The maintainer's stats have no
  such pair.

## Design

### The rule

A pure function takes the plotted runs' scores **in the order played**, and
the heights of everything else drawn. It returns the view and the hidden
runs, or nothing. Score vs Time draws a new PB after runs that tie it in the
same second, so the order drawn is not the order played.

1. With 20 plotted runs or fewer there is no fit, since the newest 20 always
   stay. A short history is always shown whole, first attempts included.
2. The fence is Q1 - 1.5 IQR of the plotted scores, with inclusive quartiles,
   as the typical score's bands use. With an IQR of 0 there is no fit: the
   fence would be Q1 itself, and a run just under it isn't far below anything.
3. The low end is the lowest of: the runs at or above the fence, the newest
   20, and the PB and threshold lines while they are drawn. With **Show all
   ranks** on, every rank line drawn counts too.
4. Near misses come back. The next run down is brought into view while it is
   within 15% of the view's height of the low end, and so on down.
5. The view's bottom edge is 5% of its height below the low end, as the zoom
   refit pads.
6. The low end drops to the nearest rank line at or under the lowest run in
   view, when one is drawn and is lower. That lowers the edge, which can show
   one more run with a lower rank under it, so this repeats until the low end
   stops moving. Step 4 isn't applied again.
7. **A run is hidden when its score is under that edge,** and nothing else
   decides it: the note, the arrows and the limits all use this one set. There
   is a fit only if it holds at least one run and at most 10% of those
   plotted.
8. There is a fit only if the height from the low end to the top of
   everything drawn is at most 75% of what it would be otherwise. That other
   height leaves out rank lines at the bottom, except under Show all ranks,
   so a far lower rank is never the reason for a fit. No height, no fit.
9. When rank lines carry [accuracy targets](../glossary.md#accuracy-target),
   there is a fit only if at least one of them is in view.

The top is always the top of everything drawn, a threshold above the PB and
the next rank up included.

**Score vs Run and Score vs Time only.** Score vs Sensitivity compares
sensitivities, and a low one is the comparison's result, not noise.

The numbers are constants with no control of their own. They can change in a
later release without touching anyone's stored choice.

### What the player sees

With the switch off, or on a chart with no fit, all of this is as it is
today. With a fit:

| What happens | What the chart shows |
| --- | --- |
| A new figure: first load, a new run, any chart option | The fitted view |
| Double-click, in the fitted view | Every run |
| Double-click, anywhere else | The fitted view |
| "Reset axes" | The fitted view |
| "Autoscale" | Every run |
| Zoom the x axis | The score axis refits to the runs in that window, as today |
| Double-click the x axis alone, after a zoom | The fitted view, but a score range the player dragged is kept, as today |
| Drag the score axis | That range |
| Hide or show a series in the legend, in the fitted view | The view stays |

"Every run" is today's full range, which leaves out a series hidden from the
legend. A run on another scenario with Follow off changes the ring and nothing
else, so it leaves the view, the note and the arrows alone.

The note and the arrows show in the fitted view and nowhere else.

The typical score's line and bands may run off the bottom on the left, where
hidden runs still count in them. Rank lines under the view go out with the
runs, and so do their accuracy targets, as on a zoom. The rank just passed
stays, and steps 6 and 9 mean a chart with targets never opens with none in
view and no reason given.

### The note

- It counts the hidden runs.
- It is a chart annotation under the x axis's title, left-aligned, in the
  style of the accuracy targets note: 12 px, slightly faded, with the bottom
  margin at 112 px. When both notes show, the accuracy targets note takes a
  second line under it, and the margin is 130 px. The margin stays while the
  note is hidden, so a double-click doesn't make the plot jump.
- It is hidden while the run points are hidden from the legend.
- As an annotation it is in a downloaded PNG, where it says why runs are
  missing.

### The arrows

- One series of downward triangles just above the view's bottom edge, each at
  its run's own place on the x axis, with that run's id, hover text and tag.
  It has no legend entry.
- **One writer decides whether they show.** In the fitted view the script
  gives them the run points' own visibility, so hiding the points hides them,
  and a double-click out and back doesn't bring them back alone. Anywhere
  else they are off. They share no legend group.
- **They are never scores.** The zoom refit skips the series, so an arrow
  can't hold a zoomed view open.
- Runs at the same place on the x axis have arrows on top of each other. The
  note still counts each run, and the hover and the click name one of them.
  Every run in view tells them apart.
- They take **Point color**, because an arrow is a run point that is out of
  view. **Point size** doesn't change them.
- A new PB below the view shows as an arrow, not a star. The run list still
  stars it.

### Where it lives

- The rule: a new pure module beside `source/plot/plot_service.py`.
- `generate_graph` in `source/pages/run_history.py` applies it last, once the
  PB and threshold lines are on the figure, and takes the switch as an input.
- `assets/homeGraphZoomFit.js` tells plotly which view is the first, shows
  and hides the note and the arrows, skips the arrows in its refit, and
  returns a lone x axis double-click to the fitted view. It already owns this
  axis's zoom, and already relies on plotly.js internals. If a later
  plotly.js drops the ones named here, a double-click still shows every run,
  and only the way back is lost.
- `source/components/chart_options.py` gains the switch, its help, and the
  arrows' color.

### Copy

- Group heading: `Score Axis`. It is a group of its own, after Overlays,
  because the switch draws nothing over the chart.
- Switch: `Fit to most runs`
- Its help: `Fits the score axis to most of your runs when a few far lower
  ones would stretch it. A note under the chart says how many are below the
  view. **Score vs Sensitivity** isn't fitted.`
- The note, for one run: `1 run is below this view. Double-click the chart to
  see it.`
- The note, for more: `{n} runs are below this view. Double-click the chart
  to see them.`

The arrows add no words: their tooltip is the run point's.

### Terms

> ### Fitted view
>
> A score range on the Run History chart that leaves a few far lower runs
> below the view, so the rest have more room. Those runs are still plotted at
> their own scores. While the run points show in the fitted view, the chart
> counts and marks the ones below it. A chart that shows every run is not in a
> fitted view ([run_history.md](../specs/run_history.md#the-chart)).
>
> - On screen: the **Fit to most runs** switch, and "below this view" in the
>   note.

### Decisions this changes

- [2026-10-12](../decision_log/2026/2026-10-12-the-run-history-chart-plots-every-run-and-draws-no-summary-line.md),
  every run in the range. Every run is still plotted, and the chart still
  opens with all of them in view unless the player turns this on. The entry
  gets a dated note when this ships.
- The chart's spec gains the fitted view, and "Share chart" sends the note,
  the arrows and the fitted range while they show.

### Alternatives rejected

- **A button on the chart that offers the fit where it would help.** It would
  make an off switch easier to find. It also puts a permanent control on
  every stretched chart, for players who have not asked and may not want it.
  The switch can ship alone, and a button can follow if players miss it.
- **Never fitting "All runs".** It would matter if the fit were on to start.
  A player who has turned it on wants it, and on most scenarios "All runs" and
  "Last 100 runs" are the same runs.
- **Make "Last 50 runs" the default range.** It hides up to 50 runs to fix a
  problem that a handful cause, and does nothing for a scenario with fewer.
- **Remember a zoom per scenario.** It needs a store, goes stale as scores
  rise, and has to be set by hand on each scenario.
- **A broken axis, or low runs drawn at the bottom edge as ordinary points.**
  Both misstate a run's height. An arrow says "below here" and claims no
  height.
- **Fitting where only a band is cut and no run is hidden.** It would help a
  few more charts, but with no note and no arrow to say the axis was fitted.

## Out of scope

- High outliers. The top of the chart is the PB, which has to stay in view.
- The fit on Score vs Sensitivity. That mode's redesign is separate work.
- Controls for the rule's numbers.
- Excluding a run from any figure. #480's closing comment says when to reopen
  that.

## Delivery plan

One PR, which ships this proposal: the rule, the switch, the note, the arrows,
the script, and the docs. The README's Features line and the user guide are
where a player learns the switch exists, since it starts off, so both are part
of it. It depends on nothing in flight. The arrows are the
one piece that could be split off, and they are too small to be worth a PR of
their own.

## Testing

- **The rule,** as a pure function: 20 plotted runs and 21; a gain of 25% and
  one just short; a score exactly on the bottom edge, and one inside the
  padding, neither hidden; 10% hidden and one run more; near misses, and a
  chain of them; an IQR of 0, and no height left; a PB that ties another run in the same second at the edge of the
  newest 20; each line holding the view open, and a hidden line holding
  nothing; a far lower rank never causing a fit; the rank just passed staying,
  and staying when the padding shows a lower run under it; accuracy targets
  all out of view, and one in view; Show all ranks with a rank between the
  lowest run and the low end. The promises in SA1 are also checked together on
  random charts.
- **The figure:** the range, the note for one run and for more, both notes'
  places and the margin, and the arrows' places, ids and hover text, in both
  modes. With the switch off, the figure equals today's.
- **In a browser,** in the existing Run History browser suite: every row of
  the table under What the player sees; the points hidden, a double-click out
  and back, and the points shown again; a run on another scenario with Follow
  off, in each view; a zoom onto a hidden run; an arrow's
  hover and click, and its row's highlight both ways; two hidden runs at one
  timestamp; both notes on a narrow plot.
- **By hand:** Firefox, light and dark, at 2560 px and at 1536 px.
