# 2026-10-29: The Latest-Run Card Is As Wide As The Run List's Minimum

Status: Accepted

The latest-run card is now 480px wide, the run list's minimum, instead of
500px. The default list sits at that minimum, so the card and the list line
up on the default page. A list that shows more columns still widens under the
PB card and leaves the card where it is.

**Superseded in part (2026-12-22).** [The session line gives the scenario's time in runs](2026-12-22-the-latest-run-card-shows-the-scenarios-time-in-runs-in-its-session.md):
the card no longer shows the line this entry measured as its widest, and the
new one fits one line at the card's 380 px minimum, so the narrow floor is
159 px, where this entry left it at 177. The 480px width, the 135px wide
floor and the ruling that the comparison's two halves share a line stand.

**Maintainer direction, 2026-10-29.** "The only option that seems reasonable
so far is basically just option B, but only shrinking the Latest Run so that
it lines up with the Run History panel's minimum width." The layout built on
it was then chosen as "Copy A"
([the marks column's entry](2026-10-29-the-run-lists-marks-column-is-30px-and-three-columns-share-its-spare-room.md)).
Built in
[#445](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/445).
Current behavior is in
[run_history.md](../../specs/run_history.md#the-top-row).

**The rule.**

- `--run-history-card-width` is `var(--run-history-list-width)`, so the card
  is the list's minimum by definition, and a change to one is a change to
  both. The card's width stays its own: the list's need never moves it, so
  a wider list never wraps the top row, which is why it got a width of its
  own ([2026-10-22](2026-10-22-the-latest-run-card-keeps-a-500px-width-of-its-own.md)).
- With the default columns the list needs 407px and takes its 480px minimum
  ([Shots Fired starts hidden](2026-10-29-the-run-lists-shots-fired-column-starts-hidden.md)),
  so the card's edges are the list's at every zoom level. Adding columns
  widens the list under the PB card, as before.
- The top row's first column gains the 20px.

**The card's lines fit.** Measured in Firefox 158 in the card's own classes
and fonts, every line the card can show fits a card of about 420px: the
widest is an older year's session with a three-digit run number and an
unknown time, `Run 124 (Dec 17, 2025, 12:48 AM session) · Time on this
scenario unknown`. A new PB has no typical phrase, so its comparison is its
gain alone. In the wide layout every line still fits on one at 480px.

**Set aside: the comparison on two lines.** The maintainer asked why the
typical phrase and the PB's percentage share one line, and the PR first put
each on a line of its own. The extra line raised the card's tallest state
to six lines: with the top row's 12px offset above and 12px under the last,
its floor became 161px in the wide layout and 179px in the narrow one,
measured in Firefox and Edge. The card then set the row's height, about
20px taller than the 141px the PB card set with a KovaaK's username, so the
chart lost that height. Shown the cost, the maintainer dropped it on
2026-10-29: "Drop it". The comparison stays one line, and the floors stay
135px and 177px.
