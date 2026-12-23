# 2026-12-22: The Scenario Note Fills The Room Its Row Leaves

Status: Accepted

The scenario note card on Run History now takes all the room between the
dropdowns and the score cards, however wide the page is. Before this, the card
and its text each stopped at a fixed width, so on a wide window collapsing the
navigation bar widened a blank gap instead of the note. Fewer of a note's
lines wrap now, and on a very wide window its lines get long.

**Direction and ruling.** The maintainer, 2026-12-22: "Scenario Notes size
should properly auto-resize when the sidebars collapse/uncollapse. Currently
there is too much wasted whitespace." An advisory consult with
`claude-fable-5-2` at xhigh recommended no limit on the card or the text.
Asked whether to go ahead with no limit on line length, or to limit the text
to 1,060 px first, and told that this drops the limit they had ratified for
3840 px windows, the maintainer answered: "Yes, no limit." This reverses one
part of SN2 in
[the note card entry](2026-10-18-run-historys-top-row-shows-the-selected-scenarios-note.md),
its 800 px cap. Built in
[#493](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/493).
Current behavior is in
[run_history.md](../../specs/run_history.md#the-scenario-note-card).

**What was wrong.** The card already followed the row, from 240 px, but had
`max-width: 800px`, and its text had `max-width: 75ch`, which is 566 px. At
2560 px, the maintainer's window, the card is 781 px with the navbar open, so
the 225 px that collapsing it frees went almost whole to the gap before the
score cards. The text never passed 566 px in either state.

**The rule.** Neither the card nor its text has a maximum width. The card's
240 px and 132 px minimums, its place in the row, and its box following the
row and never the note are unchanged.

**A wider page can still narrow the note**, as it could before. Where the
added width brings another card back onto the note's line, the note gives up
the room that card takes. Collapsing the navbar does this at 1800 px, where
the score pair comes back and the card goes from 615 to 323 px, and at
1200 px, where the dropdowns do and it goes from 447 to 320 px.

**Why.**

- Without the card's cap alone, the blank room moves inside the frame: a
  1006 px card around 566 px of text.
- With the navbar collapsed at 2560 px, a text cap leaves lines wrapping
  beside blank card. Of the maintainer's 39 notes, 26 have a wrapped line at
  566 px, 21 at 755 px, and 14 at the full 980 px.
- The editor's text box already filled the card, so a saved note wrapped
  sooner than it did while it was typed. The two now wrap at about the same
  width.
- About five lines show at a time and the note keeps its own line breaks, so
  a long line costs a reader less here than in a page of prose.

**What it costs.** The caps kept a line readable on a wide screen. In the note
measured below, the longest line was 98 characters. It is now 129 at 2560 px
with the navbar open and 166 with it collapsed, and 334 and 368 at 3840 px.
The maintainer's 4K monitor runs at 150% scaling, so its window is 2560 px and
not 3840.

**What it doesn't do.** The extra width shows little more text. These counts
are for five full lines in view, which is what the card shows at the row
height measured below, unless the PB card shows a hint. Of the 39 notes, 31
show whole at 566 px and 33 at 755 px, and no greater width adds one. The
share of all their text in view goes from 74% at 566 px to 76% at 755 and 78%
at 980. Of the six notes still cut, three show no more at any width, because
their own line breaks fill the five lines. While the PB card shows a hint, as
it does with no KovaaK's username set, the note's lines start 12 px higher and
a sixth full line shows: 33 notes show whole at 566 and at 755 px, 34 at 980,
and 35 at 2035.

**Measured** in headless Edge on a 1,206-character note, the old caps injected
for the first figure of each pair. Firefox matched to 0.3 px at 2560 and
3840 px.

| Window | Navbar | Card | Text | Gap before the scores | The note's lines |
|---|---|---|---|---|---|
| 2560 | open | 781 → 781 px | 566 → 755 px | 12 → 12 px | 19 → 16 |
| 2560 | collapsed | 800 → 1006 | 566 → 980 | 218 → 12 | 19 → 14 |
| 3840 | open | 800 → 2061 | 566 → 2035 | 1273 → 12 | 19 → 11 |
| 3840 | collapsed | 800 → 2286 | 566 → 2260 | 1498 → 12 | 19 → 11 |

The row stays 143.4 px tall in all of them. The build measured had no username
set, so six full lines of the note show.

From 1100 to 2600 px, in steps of 50 px up to 1900 and 100 px after, the row's
height and the line the score pair is on are the same with the caps and
without them. The text cap was also reached below 1900 px, where the score
pair sits on the line below the note: the text goes from 566 to 614 px at
1600 px with the navbar collapsed, and to 589 and 639 px at 1800 and 1850 px
with it open. At 1920, 1707, 1536, 1100 and 800 px neither cap was reached,
and nothing changed.

**Set aside.**

- A higher cap on the card, which brings the gap back at the next width up.
- A cap on the text alone, at about 140 characters wide (`140ch`, 1,060 px),
  with the card still filling the row. It leaves no gap and changes nothing at
  2560 px. At 3440 and 3840 px it would wrap a 300-character line into two
  rows, which read more easily than one. No player is known to use a window
  that wide, and the number would depend on the widths of the row's other
  cards.
