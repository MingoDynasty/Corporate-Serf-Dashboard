# 2026-12-23: Runs Below A Fitted View Get A Note And Arrows That Hover

Status: Accepted

When a fitted chart leaves runs out of view, a note under it says how many and
how to see them. An arrow at the bottom edge marks each one, and it hovers,
links to the run list and opens the run just as a run point does. Both show in
the fitted view and nowhere else. A double-click shows every run, and another
one leads back.

**Ruling and delivery.** SA3 of the score axis fit proposal,
[#490](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/490),
ratified by the maintainer on 2026-12-23 at `51259696`: "I ratify all three".
Before that, on hoverable arrows: "we'd have to weigh the tradeoffs if it's
worth it". Built in
[#495](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/495).
Current behavior is in
[run_history.md](../../specs/run_history.md#the-fitted-view). Which runs go is
[SA4's entry](2026-12-23-the-score-axis-fit-hides-at-most-the-lowest-1-percent-and-never-a-band.md).

**Why both.** The note alone says how many. The arrow says where, and what the
run scored, without leaving the view. It also keeps the chart and the list
linked: without one, hovering a hidden run's row would outline nothing.

**Why the hover costs nothing.** `assets/runHistoryHover.js` knows a run point
by its trace's `meta` and `ids`, and the tooltip reads its text from the point
and never from its height. The arrows are a scatter series with the run points'
tag, ids, `customdata` and `hovertemplate`, so the tooltip, the click and the
list highlight needed no change there.

**What the arrows must not do,** and where each is held:

- **Count as a score.** The zoom refit in `assets/homeGraphZoomFit.js` skips the
  series.
- **Show outside the fitted view, or for points the player has hidden.** One
  function writes the visibility of the arrows and the note. In the fitted view
  it gives the arrows the run points' own. With two writers, a double-click out
  and back showed arrows for hidden points.
- **Undo a zoom.** That function calls `Plotly.update`. dcc.Graph copies every
  relayout into its figure from props that can predate the player's zoom, and it
  doesn't listen for an update's event.

**The first view is plotly's private state.** plotly.js records the view its
double-click and "Reset axes" return to when it first plots a graph, and this
graph starts as an empty placeholder. So after each draw the script sets the
score axis's `_rangeInitial0`, `_rangeInitial1` and `_autorangeInitial` (read in
the bundled 4.1.1). If a later plotly.js drops them, a double-click still shows
every run, and only the way back is lost.

A double-click on the x axis alone never reaches the score axis in plotly, so
the script sends that one back itself, unless the player dragged it. It does so
from every run as well as from a refit, because a zoom onto a stretch with no
runs refits nothing.

**A loop the prototype had.** The zoom refit pads by 5%, as the fit does. A zoom
that leaves out only the hidden run can therefore land on exactly the fitted
range, and does on Ground Plaza Sparky V3. A double-click on the x axis then
found the score axis already where it was sending it, sent it again, and got
the same event back without end. It took a zoom somewhere else first. The
script stops when the axis is already there.

**The arrow is stood off in pixels.** The prototype placed it a share of the
view's height over the edge, and on a plot 103 px tall the edge cut its tip off.
It is now a `triangle-up` turned to point down at the edge itself, with a
`standoff` of 6 px. `cliponaxis=False` would have been simpler, but plotly.js
4.1.1 ignores it on a figure whose traces use a `zorder`, as the typical score's
do.

**The arrows take Point color and not Point size.** An arrow is a run point that
is out of view. The run points carry no color of their own under Default, since
they are the figure's first trace and take the template's first color, so the
styling step gives the arrows that color by name.

**Left as they are.**

- Runs at one place on the x axis have arrows on top of each other, and the
  hover and the click name one of them. The note counts each.
- A new PB below the view shows as an arrow and not a star. The list still
  stars it.
- Two double-clicks close together can land back where they started. plotly.js
  4.1 gives a double-click 500 ms, and it miscounted pairs 350 to 450 ms apart
  on the chart without a fit too, where nothing on screen shows it. At 700 ms
  every one counted.
