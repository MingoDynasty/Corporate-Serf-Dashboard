# 2026-12-22: The Latest-Run Card Shows The Scenario's Time In Runs In Its Session

Status: Accepted

The latest-run card's session line now says how long the scenario's runs took
in that session and how many there were. It used to give the run's number and
a time that counted the breaks between runs. The line reads the same whether
the session is still going, just ended or years old, and its hover names the
session.

**Ruling and delivery.** TD4 of the definition of time proposal,
[#491](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/491),
ratified by the maintainer on 2026-12-22 at `d67b363b`: "Ratify all five".
The row was amended in review. The maintainer first asked for the scenario's
time in the session in place of the run's number, with the rest in a hover, and
after the first reviews chose to keep the count visible beside it.
Built in
[#492](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/492). Current behavior is in
[run_history.md](../../specs/run_history.md#the-latest-run-card).

**The line.** `Session: 11 min in 6 runs`, where it read `Run 6 this session ·
19 min on this scenario` for the same six runs of Air CELESTIAL No UFO Medium
on 2026-12-10. Both numbers cover the scenario's runs in the latest run's
session, over every return to the scenario. The hover opens with `6 runs on
this scenario · Dec 10, 4:59 PM session`, the session named as the run list
names its row, then says what isn't counted, as Scenario Stats' hover does.

**Why.**

- **The time is shown nowhere else.** Scenario Stats is lifetime, and a session
  row counts every scenario and the breaks.
- **It leaves out breaks,** as every scenario figure does under
  [the two lengths' rule](2026-12-22-time-in-runs-and-session-length-each-have-their-own-total.md).
  The old time would have read 5 minutes or more over the runs in 14% of 2026's
  5,195 readings. The worst was `1 hr 12 min` for 31 one-minute runs.
- **The count says whose time it is.** `Session: 11 min in runs` reads as the
  whole session's, and that session held 30 minutes in runs over 25 runs of
  five scenarios. 150 of 2026's 171 sessions hold more than one scenario.
- **The count isn't always in the list under the card.** Under All scenarios it
  shows only for the scenario just played: 800 of the 886 have no run in the
  newest 30 sessions.
- **One form for every session.** The old line had three, and changed with no
  run landing 30 minutes after the last one. The card's first line already
  gives the run's age.
- **The cost:** in 93% of those readings the minutes equal the count, so the
  line reads like `6 min in 6 runs`.

**The narrow floor.** The session line now fits one line at the card's 380 px
minimum: the longest measured, `Session: at least 20 hr 34 min in 1,234 runs`,
is 224 px of its 354. So the tallest state in a page area of 900 px or less is
the comparison on two lines and every other line on one. Its lines take 133 px;
with the top row's 12 px above, 12 px below, and both borders, the floor is
159 px, where it was 177. The wide floor stays 135 px.

**In the code.** `LatestRun` holds `session_time` and `session_name` in place
of `session`, and `_which_session` and the sum over visits are gone.
`show_latest_run` no longer takes the page's store for a session in progress as
an input: the line doesn't depend on it, and rewriting the card there would
close an open hover for nothing. The 30-second tick still rewords the run's
age.

**Rejected or not taken.**

- **`Session: 6 runs · 11 min`,** which the maintainer read as time that could
  include breaks.
- **`Session: 6 runs · 11 min in runs`,** which says the same with "runs"
  twice.
- **`Session: 11 min in runs on this scenario`,** the clearest form without a
  count.
- **No line at all.** Simplest, and the scenario's time in a session would then
  be shown nowhere.

**What this changes.** Each keeps its text and gains a dated note.

- [2026-10-12, a past run's check](2026-10-12-a-past-runs-check-is-judged-against-the-pb-it-was-chasing-under-its-own-version.md),
  [2026-10-18, the card's rule](2026-10-18-the-latest-run-card-reports-the-selected-scenarios-latest-run.md)
  and [2026-10-25, the card's last line](2026-10-25-the-latest-run-card-ends-with-the-runs-cm360-and-accuracy.md):
  the session line's words, its number and its time.
- [2026-10-25, the three score cards line up](2026-10-25-run-historys-three-score-cards-line-up-from-the-top.md)
  and [2026-10-25, the typical score at session start](2026-10-25-the-latest-run-card-measures-the-run-against-the-typical-score-at-session-start.md):
  the narrow floor.
- [2026-10-29, the card's width](2026-10-29-the-latest-run-card-is-as-wide-as-the-run-lists-minimum.md):
  the line it measured as the card's widest, and the narrow floor.
