# Fit The Score Axis To Most Runs

Status: Proposed
Date: 2026-12-22

## TL;DR

A few low runs, usually a player's first attempts, can stretch the Run
History chart until recent runs sit squashed in a thin band. This proposal
lets the score axis leave such runs out of view when that makes the chart at
least a quarter shorter. The chart then says how many runs are below the
view, and marks where each one is with an arrow that answers a hover. A new
switch in Chart options turns the fit off, and no run, score or saved file
changes either way.

## Decisions needed

Three rulings, SA1 to SA3. Nothing is ratified. The maintainer set the
direction on 2026-12-22, after closing
[#480](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/480):
"it is mostly simply a chart problem", and asked to investigate fitting the
axis to most runs. They then tried a live prototype built on their own stats,
and asked for the switch and for the arrows' hover to be weighed. Each row
quotes what they said. Everything else is author-owned, in
[Design](#design), and open to challenge too.

### SA1. The chart may open with far lower runs out of view

Status: open.

The material consequence: since
[2026-10-12](../decision_log/2026/2026-10-12-the-run-history-chart-plots-every-run-and-draws-no-summary-line.md)
the chart has opened with every run of its range in view. On some scenarios
it no longer would. Of the 21 runs this leaves out on the maintainer's stats,
17 are among the first five they ever played of that scenario, so what goes
out of view is mostly early progress.

**Recommendation: yes, under a rule that acts only where it clearly helps. A
run may go below the view when its score is more than 1.5 interquartile
ranges under the first quartile of the plotted runs, and only when leaving
such runs out makes the chart at least 25% shorter. The newest 20 plotted
runs, the PB line and the score threshold line always stay in view.**

- **It is worth having where it acts.** It changes 7 of the 71 scenarios the
  maintainer played in the last 90 days with 10 runs or more. On those, what
  is in view spans 47% to 67% of what it did before. Ground Plaza Sparky V3
  and B180T Voltaic Easy, which started this, gain the most.
- **The 25% test is what keeps it honest.** The same outlier rule without it
  puts runs out of view on 32 of the 71, and only 11 of those charts get a
  quarter shorter.
- **It is steady while playing.** Replayed over the 2,390 runs of those 90
  days, the fit switched on or off 19 times. Protecting only the newest run
  and not the newest 20 makes that 42.
- **If the maintainer chooses otherwise,** nothing is built. "Last 50 runs"
  stays the only remedy. It gives Sparky the same spread of runs, but leaves
  B180T at 82% of its height, and does nothing for a scenario with 50 runs or
  fewer.

### SA2. A Fit to most runs switch, on to start

Status: open. The maintainer, 2026-12-22: "give the user an option to always
show the full chart, without any data points cut off".

The material consequence: the default can't change after release. Dash drops
a remembered choice when a later version draws another default
([2026-10-30](../decision_log/2026/2026-10-30-an-accuracy-targets-switch-in-chart-options-starts-off.md)),
so changing it later would override every player who had chosen.

**Recommendation: a switch in Chart options, on to start. Off is today's
chart, with nothing added.**

- **Why a switch, when a double-click already shows every run.** The view is
  rebuilt by every new run, every change of scenario and every chart option.
  A player who always wants every run would double-click after each one.
- **Why on.** It acts on few charts, only where it helps, and says so on the
  chart when it does. Off to start, few players would ever find it.
- **If off to start,** no chart changes until a player opts in. That is the
  safer choice if SA1's cost feels too high, and it is just as permanent.

### SA3. Runs below the view get a note, and arrows that answer a hover

Status: open. The maintainer, 2026-12-22: "if we choose the arrows, then an
additional QOL could be to make the arrows hover-able", and "we'd have to
weigh the tradeoffs if it's worth it".

The choice is between a note alone, a note with plain arrows, and a note with
arrows that hover like a run point.

**Recommendation: the note and the hoverable arrows.** I recommended the note
alone before testing this. Building it changed my mind:

- **Hover costs almost nothing once there are arrows.** Run points are
  recognized by a tag and their run ids
  ([`runHistoryHover.js`](../../assets/runHistoryHover.js)), and their hover
  reads its text from the point and not from its height. An arrow drawn as a
  chart series with the same tag, ids and hover text gets the same tooltip, a
  click that opens the run, and the highlight in the run list. In the
  prototype that took no new handling, and all four of Sparky's arrows gave
  exactly their run points' tooltips.
- **Plain arrows cost about the same and do less.** They would have to be
  drawn some other way, or have their hover turned off.
- **What the arrows cost over the note alone** is one more series to build,
  and a few lines that hide it whenever the view is not the fitted one, where
  an arrow would point at nothing.
- **If the note alone is chosen,** the player is still told how many runs are
  out of view and how to see them, but not where they are or what they
  scored.

## Problem

### What the chart does today

The chart sets no range for its score axis, so plotly fits it to everything
drawn: the run points, both bands of the typical score, the PB line, the
score threshold line, and any rank lines. One low run sets the bottom for all
of them.

Zooming the x axis refits the score axis to the runs in view
([run_history.md](../specs/run_history.md#the-chart)), but any new figure
drops the zoom, so it has to be redone after every run.

### Two answers were tried and closed

- [#469](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/469)
  added "Last 12 months" and "Last 2 years" as ranges. Closed 2026-12-21: age
  is the wrong test.
- [#480](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/480)
  let a player exclude a run from the chart and the typical score. Closed
  2026-12-22: odd runs are too rare, and barely move a median. It added a
  saved file, and a second kind of run for every figure to account for.

### Verified facts

Measured on the maintainer's stats folder on 2026-12-22: 10,860 runs, and 71
scenarios played in the last 90 days with 10 runs or more. One established
player's history says little about others'.

- **The problem is narrow.** On the median scenario the newest 20 runs
  already use 68% of the chart's height.
- **Low runs are the cause, not the bands.** At the default range, letting
  the bands run off the bottom without letting any run go changes nothing: a
  band is a percentile of runs, so it never sits below the lowest of them.
- **Rules compared,** at the default range, with the threshold line left out
  except in the last row:

  | A run may go out of view when it is | Scenarios affected | Runs out of view | Charts 25% shorter |
  | --- | --- | --- | --- |
  | below Q1 - 1.5 IQR | 32 | 57 | 11 |
  | below Q1 - 3 IQR | 7 | 10 | 5 |
  | in the lowest 5% | 55 | 155 | 11 |
  | older than the newest 50 and lower than all of them | 29 | 195 | 10 |
  | older than the newest 20 and lower than all of them | 54 | 681 | 37 |
  | **SA1's rule** | **7** | **21** | **7** |

- **SA1's rule in each range,** run on figures from the app's own builder:

  | Chart | Scenarios fitted | Runs out of view | Fitted with no run out of view |
  | --- | --- | --- | --- |
  | Last 100 runs, Last 200 runs, All runs | 7 | 21 | 0 |
  | Last 50 runs | 12 | 19 | 3 |
  | Score vs Time, Last 90 days | 6 | 2 | 4 |
  | Score vs Time, All time | 7 | 21 | 0 |
  | Last 100 runs, Rank thresholds drawn | 7 | 21 | 0 |
  | Last 100 runs, Show all ranks on | 2 | 4 | 0 |

  The last column is a range whose bands still count runs from before it. The
  fit lets part of a band run off the bottom and hides no run.

- **Plotly forgets a half-open range here.** The graph starts as an empty
  placeholder, and a range of `[low, null]` lost its state on the page's
  first load. A full range, both ends given, survived.
- **Plotly remembers the placeholder as the chart's first view,** so its own
  double-click never returned to the fitted view. Setting the axis's
  `_rangeInitial0`, `_rangeInitial1` and `_autorangeInitial` after each draw
  fixed double-click, "Reset axes" and "Autoscale" together. Tested on the
  bundled plotly.js 4.1.1, in Chromium.

### Not checked

- **Firefox.** Everything here was tested in Chromium.
- **Another player's stats.**
- **The arrows' legend group** and the note as a chart annotation, both in
  [Design](#design). The prototype draws the note over the page instead.

## Design

### The rule

A pure function takes the plotted runs' scores in the order played, and the
heights of everything else drawn, and returns the view's low end or nothing.

1. With 20 plotted runs or fewer there is no fit, since the newest 20 always
   stay in view. So a short history is always shown whole, first attempts
   included.
2. Runs below Q1 - 1.5 IQR of the plotted scores may go. The low end is the
   lowest of the runs that stay, the newest 20, the PB line and the threshold
   line, each line only while it is drawn.
3. The fit applies only if the height from there to the top of everything
   drawn is at most 75% of the height without it.
4. The view is that range, padded by 5% of its span at both ends, as the zoom
   refit pads.

**Rank lines never cause a fit.** Today's chart draws the nearest rank below
the player's scores, which can be far below. Counting it would fit five more
scenarios, four of them without hiding a run. When runs do cause a fit, the rank lines
under the view go out with them, as they do on a zoom. With **Show all
ranks** on, every rank line stays in view, because an axis that covers the
whole ladder is what that switch is for.

**Score vs Run and Score vs Time only.** Score vs Sensitivity compares
sensitivities, and a low one is the comparison's result, not noise.

The quartiles, the 25% and the 20 are constants with no control of their own.

### What the player sees

- The chart opens on the fitted view when the rule applies. The typical
  score's line and bands may run off the bottom on the left, where the low
  runs still count in them.
- **A double-click shows every run, and another returns.** From a zoom, a
  double-click returns to the fitted view. "Reset axes" returns to the fitted
  view, and "Autoscale" shows every run.
- Zooming the x axis refits the score axis to the runs in that window, as
  today, so zooming in on a low run shows it.
- A new figure returns to the fitted view, where today it returns to
  everything.
- On a chart the rule doesn't change, all of this is as it is today.

### The note

- It counts the plotted runs below the view, and shows only in the fitted
  view and only when there is one.
- It is a chart annotation under the x axis's title, left-aligned, in the
  style of the accuracy targets note: 12 px, slightly faded, with the bottom
  margin grown to make room. When both notes show, the accuracy targets note
  takes a second line under it.
- The prototype put it level with the axis title. It is about 330 px wide, so
  there it would run into the title on a plot narrower than about 690 px.

### The arrows

- One series of downward triangles just above the view's bottom edge, each at
  its run's own place on the x axis. It carries the runs' ids, hover text and
  tag.
- It has no legend entry. It shares the run points' legend group, so hiding
  the points hides the arrows.
- It takes the run points' generated color in each theme. **Point color** and
  **Point size** don't change it, as they don't change the stars' color.
- It is hidden whenever the view is not the fitted one.
- A new PB below the view shows as an arrow, not a star. The run list still
  stars it.

### The switch

It sits in Chart options in a group of its own, after Overlays, because it
draws nothing over the chart. The browser remembers it, as it does the other
switches.

### Where it lives

- The rule: a new pure module beside `source/plot/plot_service.py`.
- `generate_graph` in `source/pages/run_history.py` applies it last, once the
  PB and threshold lines are on the figure, and takes the switch as an input.
- `assets/homeGraphZoomFit.js` tells plotly which view is the first, and hides
  the note and the arrows outside the fitted view. It already owns this
  axis's zoom, and already relies on plotly.js internals. If a later plotly.js
  drops the ones named here, a double-click still shows every run and only
  the way back is lost.
- `source/components/chart_options.py` gains the switch and its help text.

### Copy

- Group heading: `Score Axis`
- Switch: `Fit to most runs`
- Its help: `Leaves far lower runs out of view when that makes the chart much
  easier to read. Turn it off to always show every run.`
- The note, for one run: `1 run is below this view. Double-click the chart to
  see it.`
- The note, for more: `{n} runs are below this view. Double-click the chart
  to see them.`

The arrows add no words: their tooltip is the run point's.

### Terms

> ### Fitted view
>
> The score range the Run History chart opens on when a few far lower runs
> would otherwise stretch it. Those runs are below the view: still plotted,
> and one double-click away. A chart that needs no fit has no fitted view
> ([run_history.md](../specs/run_history.md#the-chart)).
>
> - On screen: the **Fit to most runs** switch, and "below this view" in the
>   note.

### Decisions this changes

- [2026-10-12](../decision_log/2026/2026-10-12-the-run-history-chart-plots-every-run-and-draws-no-summary-line.md),
  every run in the range. Every run is still plotted, but one may open out of
  view. The entry gets a dated note when this ships.

### Alternatives rejected

- **Make "Last 50 runs" the default range.** It hides up to 50
  runs to fix a problem that a handful cause, and the bands can still count
  the hidden ones.
- **Remember a zoom per scenario.** It needs a store, goes stale as scores
  rise, and has to be set by hand on each scenario.
- **A broken axis, or low runs drawn at the bottom edge as ordinary points.**
  Both misstate a run's height. An arrow says "below here" and claims no
  height.
- **Fit without saying so.** A chart that hides runs in silence can't be
  trusted.

## Out of scope

- High outliers. The top of the chart is the PB, which has to stay in view.
- The fit on Score vs Sensitivity. That mode's redesign is separate work.
- Controls for the rule's numbers.
- Excluding a run from any figure. #480's closing comment says when to reopen
  that.

## Delivery plan

One PR, which ships this proposal: the rule, the switch, the note, the arrows,
the script, and the docs. It depends on nothing in flight. The arrows are the
one piece that could be split off, and they are too small to be worth a PR of
their own.

## Testing

- **The rule,** as a pure function: no fit at 20 runs or fewer; a fit that
  gains 25%, and one that just misses; the newest 20, the PB line and the
  threshold line each holding the view open; a hidden line holding nothing;
  equal scores; rank lines never causing a fit, and all of them staying with
  Show all ranks on.
- **The figure:** the range, the note's count and wording for one run and for
  more, and the arrows' places, ids and hover text, in both modes. With the
  switch off, the figure equals today's.
- **In a browser,** in the existing Run History browser suite: first load,
  double-click out and back, double-click from a zoom, "Reset axes",
  "Autoscale", an arrow's hover and click, and no note or arrow outside the
  fitted view.
- **By hand:** Firefox, light and dark, at 2560 px and at 1536 px, with both
  notes showing.
