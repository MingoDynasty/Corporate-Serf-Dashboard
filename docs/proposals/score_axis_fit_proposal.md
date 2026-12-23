# Fit The Score Axis To Most Runs

Status: Proposed
Date: 2026-12-22

## TL;DR

One far lower run, usually an early attempt, can stretch the Run History
chart until all the others sit squashed in a thin band. This proposal adds a
switch to Chart options, off to start, that leaves up to the lowest 1% of
runs, rounded up, out of view when that narrows the range of scores shown by
at least 15%. The PB, the typical score's bands and the newest 20 runs always
stay in view, and the chart says how many runs are below it and marks each one
with an arrow. No run, score or saved file changes, and a player who leaves
the switch off sees today's chart.

## Decisions needed

Three rulings: SA4, SA2 and SA3. The maintainer ratified them on 2026-12-23 at
`51259696`: "I ratify all three". That settles each row as its recommendation,
SA4 and SA2 as amended in review. SA1 had been replaced by SA4. Each row keeps
what was said before the ruling, for the record. Everything else is
author-owned, in [Design](#design).

The maintainer set the direction on 2026-12-22, after closing
[#480](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/480):
"it is mostly simply a chart problem".

### SA4. What the fit may leave out of view

Status: Ratified (user), 2026-12-23: accept the recommendation below, as
amended in review. It replaces SA1. The maintainer's goal, 2026-12-22: "PBs
are generally useful to show, and the bands of the chart (e.g. Middle 80%) are
useful to show. But the few runs that fall below 1% are less useful to show,
especially if there are only a few of them, and especially if hiding them
would make the rest of the chart easier to read." They then tried this rule
in a prototype beside today's chart, and asked for the proposal to be
rewritten around it.

The material consequence: with the switch on, a chart can open with a run out
of view, and that run is usually early progress. On the maintainer's stats the
rule hides 12 runs, and 9 of them are among the first five they ever played of
that scenario.

**Recommendation: up to the lowest 1% of the plotted runs, rounded up, and
only when that narrows the range of scores shown by at least 15%. Never one of
the newest 20. The bands, the PB line and the score threshold line always stay
in view.**

- **What it gives.** It acts on 12 of the 71 scenarios the maintainer played
  in the last 90 days with 10 runs or more, and hides one run on each. The
  range gets 45% narrower on Ground Plaza Sparky V3, 38% on domiSwitch Easy,
  34% on 1w6ts reload v2, and 16% to 21% on the other nine.
- **Three of those are a clear win, and nine a small one.** In a window of
  1920 by 1080, each point of score gets 1.5 to 1.8 times the height on the
  three, and about 1.2 times on the nine.
- **It does more with a benchmark selected,** because today's chart also
  reaches down to the rank lines around the low run. Counting those, the range
  gets 15% to 45% narrower on the 43 fitted charts, with a median of 34%.
- **What it can't fix.** On B180T Voltaic Easy, one of the two charts that
  started this, the range gets only 18% narrower with no benchmark. Its Middle
  80% band starts at run 10 and counts the same two early runs that stretch
  the chart, so the band reaches almost as low as they do.
- **1% is one run on most charts,** since it rounds up: one for up to 100
  plotted runs, two for up to 200.
- **15% is a judgment.** The goal names no number. At 10% the rule acts on 17
  scenarios, at 20% on 6, and at 25% on the three clear wins alone.
- **Why the newest 20 stay.** They are the runs the typical score counts, and
  a run must not vanish as it lands. Without this, that would have happened
  twice in the 90 days replayed below.
- **Rank lines don't hold the chart open.** The rank line just under the runs
  goes out of view when it is under the view's edge, as on a zoom. It does on
  17 of the 43 fitted charts with a benchmark selected. SA1's rule kept it,
  which stopped some fits whenever a benchmark was selected. **Show all
  ranks** still shows every rank.
- **At least one accuracy target stays, when any are drawn.** The player turned
  those on, and the chart gives a reason when it has none to show. A fit that
  took the last one out of view would leave neither.

### SA1. Pivoted to SA4

The first rule hid runs under Q1 - 1.5 IQR, at most 10% of them, when that
narrowed the range by at least 25%. It brought near misses back into view, and
kept the rank just passed. The maintainer, 2026-12-22: "This seems quite
complicated." It also got most of its height by cutting the bands, on 5 of the
6 charts it fitted, and nothing on the chart said so.

### SA2. A Fit to most runs switch, off to start

Status: Ratified (user), 2026-12-23: accept the recommendation below, as
amended in review. The maintainer's lean before that, 2026-12-22: "keep the
switch, but start it off by default". They had first asked for "an option to
always show the full chart, without any data points cut off".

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
- **If on to start,** charts like the 12 above improve for everyone at once,
  and each opens with a run out of view that nobody asked it to hide.

### SA3. Runs below the view get a note, and arrows that answer a hover

Status: Ratified (user), 2026-12-23: accept the recommendation below. The
maintainer before that, 2026-12-22, on hoverable arrows: "we'd have to weigh
the tradeoffs if it's worth it".

The choice is between a note alone, a note with plain arrows, and a note with
arrows that hover like a run point.

**Recommendation: the note and the hoverable arrows.**

- **What they give.** The player sees where a hidden run is and what it
  scored without leaving the fitted view. Under SA4 there is usually one.
  They also keep the chart and the run list linked: without an arrow,
  hovering a hidden run's row would outline nothing on the chart.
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

A band can hold the chart open too. On B180T Voltaic Easy, two of the first
ten runs scored 49.0 and 54.4, and no later run is under 62. The Middle 80%
band starts at run 10, reaches down to 53.9, and climbs as more runs join and
those two leave its 20. At "Last 50 runs" neither run is on the chart, and the
band alone still stretches it.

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

  | Rule | Scenarios fitted | Runs hidden | Fits that cut a band | Switches in the replay |
  | --- | --- | --- | --- | --- |
  | SA1's rule | 6 | 10 | 5 | 18 |
  | The lowest 5%, never the newest 20 | 49 | 102 | 34 | 49 |
  | SA4's rule, for 10% narrower | 17 | 17 | 0 | 24 |
  | **SA4's rule, for 15% narrower** | **12** | **12** | **0** | **13** |
  | SA4's rule, for 20% narrower | 6 | 6 | 0 | 9 |

  A switch is the fit going on or off from one run to the next. The replay
  covers the 2,709 runs of the 90 days. It is simplified: it draws the scores,
  the Middle 80% band, the PB as it stood, and a threshold line at 95% of the
  PB's score, with no ranks.

- **SA4's rule in each range:**

  | Chart | Scenarios fitted | Runs hidden |
  | --- | --- | --- |
  | Last 100 runs | 12 | 12 |
  | Last 50 runs | 9 | 9 |
  | Last 200 runs, All runs | 13 | 13 |
  | Score vs Time, Last 90 days | 2 | 2 |
  | Score vs Time, All time | 13 | 13 |
  | Last 100 runs, one benchmark selected for each scenario | 8 | 8 |
  | The same, Show all ranks on | 4 | 4 |

- **With every benchmark that ranks them,** the 12 scenarios have 49 rank
  ladders. On 43 the chart is still fitted. On the other 6, a rank line above
  the PB leaves less than 15% to gain. Accuracy targets show on 7 of the 43,
  and each keeps at least one in view, so the promise about them turns no fit
  down here.
- **Height on screen,** fitted against today's chart, with no benchmark. The
  note's line under the chart takes 32 px, which is counted here:

  | Window | The three clear wins | The other nine |
  | --- | --- | --- |
  | 1920 by 1080 | 1.48 to 1.77 times | 1.17 to 1.24 times |
  | 1536 by 864 | 1.42 to 1.70 times | 1.12 to 1.19 times |

- **Plotly remembers the wrong first view.** The graph starts as an empty
  placeholder, and plotly keeps that as the view its own double-click and
  "Reset axes" return to. Setting the axis's `_rangeInitial0`,
  `_rangeInitial1` and `_autorangeInitial` after each draw fixes both, and
  leaves "Autoscale" showing everything. Tested on the bundled plotly.js
  4.1.1.
- **The view changes under [What the player sees](#what-the-player-sees)**
  were each driven in a live prototype in headless Chromium, at this rule: the
  legend sequence, the arrows left out of the zoom refit, and both notes
  together on a plot 287 px wide. On all 12 fitted charts the bands, the PB
  line and the threshold line were whole.

### Not checked

- Firefox, and another player's stats.
- **Point color** on the arrows.
- A real chart with two hidden runs, and so two arrows at one place on Score vs
  Time. Under this rule the maintainer's stats have none.

## Design

### The rule

A pure function takes the plotted runs' scores **in the order played**, and
the heights of everything else drawn. It returns the view and the hidden
runs, or nothing. Score vs Time draws a new PB after runs that tie it in the
same second, so the order drawn is not the order played.

1. With 20 plotted runs or fewer there is no fit, since the newest 20 always
   stay. A short history is always shown whole, first attempts included.
2. The runs that may go are the lowest 1% of the plotted runs, rounded up,
   less any of the newest 20.
3. The low end is the lowest of everything else drawn: the other runs, the
   typical score's line and both bands, faded stretches included, and the PB
   and threshold lines. A line or band that is switched off isn't drawn, so it
   holds nothing. Rank lines count only with **Show all ranks** on.
4. There is a fit only if the height from the low end to the top of
   everything drawn is at most 85% of what it would be otherwise. That other
   height leaves out rank lines at the bottom, except under Show all ranks,
   so a far lower rank is never the reason for a fit. No height, no fit: when
   everything left in view is level, there is nothing to make easier to read.
5. The view's bottom edge is 5% of its height below the low end, as the zoom
   refit pads. **A run is hidden when its score is under that edge,** and
   nothing else decides it: the note and the arrows use this one set. If no
   run is under it, there is no fit.
6. When rank lines carry [accuracy targets](../glossary.md#accuracy-target),
   there is a fit only if at least one of them is in view. This turns a fit
   down, and never moves the edge.

A run that ties one that stays is never hidden. Where two runs or more may go,
the 85% is judged with all of them gone. So a run just past the padding, more
than 5% of the view's height under the rest, can go along with a far lower
one. The top is always the top of everything drawn, a threshold above the PB
and the next rank up included.

**Score vs Run and Score vs Time only.** Score vs Sensitivity compares
sensitivities, and a low one is the comparison's result, not noise.

The numbers are constants with no control of their own. They can change in a
later release without touching anyone's stored choice, and the switch's help
changes with them.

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

The typical score's line and bands are whole in the fitted view. A rank line
under the view goes out with the run, and so does its accuracy target, as on
a zoom, and a double-click brings them back. The rule keeps one promise from
SA1's about them: a chart with targets never opens with none in view and no
reason given.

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
- Its help: `Leaves your lowest run out of view when that narrows the range of
  scores shown by at least 15%. With more than 100 runs on the chart, up to
  the lowest 1% can go, rounded up. Your newest 20, the typical score and its
  bands always stay in view. **Score vs Sensitivity** isn't fitted.`
- The note, for one run: `1 run is below this view. Double-click the chart to
  see it.`
- The note, for more: `{n} runs are below this view. Double-click the chart
  to see them.`

The arrows add no words: their tooltip is the run point's.

### Terms

> ### Fitted view
>
> A score range on the Run History chart that leaves one far lower run, or a
> few, below the view, so the rest have more room. Those runs are still
> plotted at their own scores. While the run points show in the fitted view,
> the chart counts and marks the ones below it. A chart that shows every run is
> not in a fitted view ([run_history.md](../specs/run_history.md#the-chart)).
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

- **Only "Last 50 runs", which the app already has.** On 6 of the 12 charts it
  gets as much height back as the fit, or more, Sparky's and B180T's included,
  with no rule and nothing hidden from the range. It does nothing on the other
  6: five have fewer than 50 runs, and on one the low run is among the last
  50. It is also one range for every scenario, so it drops up to 50 runs from
  each chart that has more than 50, to leave out one. A player who only wants
  recent runs should still use it.
- **Letting the start of the bands run off the bottom,** until 20 runs are
  behind them, and 2% of the runs. B180T's range gets 48% narrower. It cuts
  data the maintainer finds useful, and the note counts only runs.
- **The lowest 5%, never the newest 20.** It cuts a band on 34 of the 49 charts
  it changes. The maintainer, on B180T at "Last 50 runs": it "would cut off
  data" from the band "without really saving much height in the chart".
- **A statistical test for an outlier,** such as 1.5 IQR under the first
  quartile. With the bands whole and the same 15%, it acts on 12 charts too,
  11 of them the same. One run whose absence narrows the range by 15% is
  already far below the rest, so the test adds a term to explain and changes
  little.
- **A button on the chart that offers the fit where it would help.** It would
  make an off switch easier to find. It also puts a permanent control on
  every stretched chart, for players who have not asked and may not want it.
  The switch can ship alone, and a button can follow if players miss it.
- **Never fitting "All runs".** It would matter if the fit were on to start.
  A player who has turned it on wants it, and on most scenarios "All runs" and
  "Last 100 runs" are the same runs.
- **Remember a zoom per scenario.** It needs a store, goes stale as scores
  rise, and has to be set by hand on each scenario.
- **A broken axis, or low runs drawn at the bottom edge as ordinary points.**
  Both misstate a run's height. An arrow says "below here" and claims no
  height.

## Out of scope

- High outliers. The top of the chart stays whole: the PB, and any threshold or
  rank line above it.
- The fit on Score vs Sensitivity. That mode's redesign is separate work.
- Controls for the rule's numbers.
- Excluding a run from any figure. #480's closing comment says when to reopen
  that.

## Delivery plan

One PR, which ships this proposal: the rule, the switch, the note, the arrows,
the script, and the docs. The README's Features line and the user guide are
where a player learns the switch exists, since it starts off, so both are part
of it. It can start once this proposal merges, and depends on nothing else in
flight. The arrows are the one piece that could be split off, and they are too
small to be worth a PR of their own.

## Testing

- **The rule,** as a pure function: 20 plotted runs and 21; 100 and 101, so
  one run may go and then two; two that may go, one of them just past the
  padding; a gain of 15% and one just short; the lowest run among the newest
  20; two runs tied for lowest; a score exactly on the bottom edge, and one
  inside the padding, neither hidden; every score equal, and every score equal
  but one low run, with the threshold line off;
  a PB that ties another run in the same second at the edge of the newest 20;
  the bands and each line holding the view open, and one that isn't drawn
  holding nothing; a far lower rank never causing a fit; Show all ranks
  holding every rank; the only accuracy target below the view, and one of two.
  The promises in SA4, and a view that always has some height, are also
  checked together on random charts. In the prototype they held on 704,751,
  with bands worked out from the random runs.
- **The figure:** the range, the note for one run and for more, both notes'
  places and the margin, and the arrows' places, ids and hover text, in both
  modes. A target below the view with **Accuracy targets** on, and the same
  chart with it off. With the fit's switch off, the figure equals today's.
- **In a browser,** in the existing Run History browser suite: every row of
  the table under What the player sees; the points hidden, a double-click out
  and back, and the points shown again; a run on another scenario with Follow
  off, in each view; a zoom onto a hidden run; an arrow's hover and click, and
  its row's highlight both ways; two hidden runs, and two at one timestamp;
  both notes on a narrow plot.
- **By hand:** Firefox, light and dark, at 2560 px and at 1536 px.
