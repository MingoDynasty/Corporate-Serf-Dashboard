# 2026-12-23: A Screen Reader Hears A Value's Hover From Hidden Words In The Value

Status: Accepted

On Run History, a dotted value such as an age now ends on the words its hover
shows, hidden from sight. A screen reader reads the value and then those words.
Until now NVDA, a screen reader for Windows, said only the value, because it
doesn't read descriptions attached to plain text in its default mode. On screen
only the keyboard focus ring changes, to the app's blue one on every such value.

**Ruling and delivery.** The maintainer chose the hidden words on 2026-12-23,
after hearing what each way below gave. Current behavior is in
[run_history.md](../../specs/run_history.md#the-top-row).

**Which values.** The PB's age, score and position, the latest run's age,
typical phrase and time in runs, the scenario note's age, and Scenario Stats'
typical score, `Too few runs` and time in runs. The run viewer draws the typical
phrase with the same function, so its phrase has the words too.

**What NVDA said,** 2026-12-23, NVDA 2026.2 in Edge 159 and Firefox 162, on a
page with one value per way, reached with Tab. dmc's `Tooltip` puts its
`aria-describedby` on a box it draws round the value, 1 to 2 ms after focus.

| How the hover's words are given | Browse mode, NVDA's default | Focus mode |
|---|---|---|
| dmc's own description, focus on the value | The value alone | Edge: the value alone. Firefox: neither |
| dmc's own description, focus on its box | The value alone, said twice in Edge | The words without the value |
| A permanent `aria-describedby` on the value | The value alone | Edge: both. Firefox: the words alone |
| `aria-description` on the value | The words, then the value | Edge: both. Firefox: the words alone |
| Hidden words in the value | The value, then the words | Edge: both. Firefox: neither |

In focus mode Firefox says `text frame` for any plain text that takes focus, and
none of this changes that. Reading that page line by line, measured in Edge
alone, reads the hidden words and `aria-description`, and no `aria-describedby`.

**On the finished cards,** the same day and in browse mode, NVDA read the value
and then the hover's words at all nine values a scenario with a typical score
shows, by Tab in both browsers. Line by line gave the words too, in Firefox
mostly on a line of their own and for the eight values that pass reached.
`Too few runs` and the run viewer were not heard.

A real button differs: a permanent `aria-describedby` on it was read in both
modes and both browsers, and one that arrives 2 ms after focus was read in
focus mode alone. So a button's hover needs a permanent description, not hidden
words.

**No box inside the value.** Chromium gives a span with an `id` a box of its own
in the accessibility tree. The four values NVDA said twice in Edge were the four
whose focused element held one. The hidden words have no `id`, except the
position's: its value and its words are each written by a callback, so each
needs one, and `role="none"` takes the boxes away.
`tests/test_run_history_hover_browser.py` reads that tree and fails on a box.

**Costs.**

- The words are read on every pass, line by line too. The typical score's are
  its hover's five lines. The value comes first, so a listener can move on.
- Text selected across a value copies the hidden words with it, and the
  browser's Find matches them.
- In Firefox, NVDA now and then cuts the first letter off a button that follows
  such a value, and reads one letter past it: `dit scenario note`. It did so in
  1 of 8 steps from a value to a button, and in none of 8 before the change. The
  cause isn't known. On an earlier build **Refresh** was cut in 2 of 6 tries,
  while the position's element became focusable only once a script had run, and
  Firefox had it in its accessibility tree before focus on 1 of 10 loads. The
  element is now focusable from the start, though a tab stop only while it has a
  hover. Firefox had it on 10 of 10 loads, and **Refresh** was whole in 6 of 6.

**Rejected.**

- **The tab stop on dmc's box,** which
  [the time in runs](2026-12-22-scenario-stats-shows-the-scenarios-time-in-runs-with-its-run-count.md)
  had from 2026-12-22. An automated check found the description on the focused
  box, and NVDA never read it.
- **`aria-description`.** The words come before the value they explain.
