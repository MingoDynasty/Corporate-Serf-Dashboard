# 2026-12-23: A Leaderboards Page Shows How A Scenario's Top 100 Set Their Scores

Status: Accepted

A new page, Leaderboards, shows the accuracy and the sensitivity a scenario's
top 100 players set their scores with, as two histograms and a table. The app
could say where a player stands on a scenario, but not what good play on it
looks like. It covers any scenario whose leaderboard the app knows, played or
not, and names no player. It says nothing about speed, and nothing about the
player's own runs.

**Ruling and delivery.** LB2 to LB6 of the Leaderboards proposal,
[#496](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/496),
ratified by the maintainer on 2026-12-23: "Ratify all six with the new
sentence". LB1, when the page may contact KovaaK's, is
[an entry of its own](2026-12-23-without-a-username-the-app-contacts-kovaaks-only-when-asked.md).
Built in
[#498](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/498).
Current behavior is in [leaderboards.md](../../specs/leaderboards.md). The
figures here were measured on 2026-12-22 and 2026-12-23 on the 39 scenarios of
Viscose Benchmark S2 Medium, and on 80 bundled scenarios picked at random
outside it.

**The top 100, with the size of the leaderboard beside it (LB2).**

- Top players, and not those at the player's next rank line. In the maintainer's
  words, how to balance speed and accuracy "can only be gleaned from the top
  players". On CatClick Medium, median accuracy falls from 77% in the top 100 to
  about 58% in the middle of the leaderboard.
- 100 is one request. It is a median 0.24% of the leaderboard on what the
  maintainer had played in the last 90 days, and 6.5% on the random bundled
  scenarios, where 13 of 80 leaderboards had under 200 players. So the page
  always says out of how many.
- A top 1,000 takes ten requests. It lowers median accuracy by 4 to 5 points on
  tracking and multi-hit switching, by adding weaker players, and leaves median
  sensitivity within 3 cm/360 on 35 of 39 scenarios.
- Top 1%, top 1,000 and the players in a benchmark's top rank are all the first
  entries of the same list, so any of them can become a choice later.

**Any scenario the app has a leaderboard ID for (LB3).** The page is for deciding
how to approach a scenario, which helps most before playing it. The list is
searched and not browsed: 3,239 scenarios on a new install. It searches no
names on KovaaK's, whose search is slow and often times out. Clearing the
username takes nothing off the list, because an ID says which leaderboard a
scenario has and nothing about the player.

**Accuracy and sensitivity alone (LB4).** Both come straight from KovaaK's.
Speed doesn't: shots per second needs a one-hit scenario and a known run length.
The maintainer asked to "simplify it as much as possible for v1". What accuracy
says depends on the scenario, which the
[spec](../../specs/leaderboards.md#what-the-accuracy-chart-means) states and the
page doesn't: one sentence about accuracy against speed would be wrong on a
tracking scenario. Misses per run is the first follow-up.

**Histograms, with the numbers written on them (LB5).** The question is where
top players land.

- A scatterplot of score against accuracy misleads. The top 100 is cut off by
  score, which hides most of the link between the two: a correlation under 0.3 on
  13 of the 21 click and switching scenarios, though accuracy climbs steadily
  over the whole leaderboard on CatClick Medium, one of them.
- A box plot hides the shape. On CatClick Medium it can't show that 41 of the top
  100 play between 50 and 55 cm/360.
- The maintainer asked for the numbers inside the charts, so that "users only
  need to focus on the chart itself". Each limit is written outward from its
  band's edge, because a whole range written over its band was often wider than
  the band.

**A click on a band's name hides the band.** Decided by the maintainer on
2026-12-24 and built in
[#500](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/500). The
page shipped with those clicks turned off, and its legend's boxes read as
checkboxes that did nothing. Now a click works as it does on Run History's
legend, but at once and with no double-click.

- Rejected: names written on the chart in place of the legend, which would make
  the chart busier, a legend drawn so that it doesn't look clickable, and switches
  on the page.
- A hidden band comes back at the next redraw. Plotly's `uirevision` can't keep
  it hidden: it keeps the legend entry's state and not the shapes', so the entry
  would be faded with its band on screen.
- plotly holds a click for half a second in case it is a double-click, and then
  applies it to whatever the chart has become. A click just before a Refresh's
  answer hid a band on the new scores. With two bands a double-click adds
  nothing, since a click on the other name leaves the same one, so the wait is
  set to 0.
- Run History keeps the wait. The same setting times a double-click on its plot,
  which moves between the fitted view and every run, and its legend has more
  entries for a double-click to isolate one of. The maintainer chose to judge
  instant clicks here first, and may bring them to Run History's legend later.

**Called Leaderboards (LB6),** in the navbar after Playlists. The maintainer
expects to add player names and the player's own data, and the name fits those.
`Leaderboard Stats` describes this version more exactly.

**Junk sensitivities are unknown.** A few stored values can't be real, such as
0.4 cm/360 at position 6 on ww4t Voltaic. Of 10,844 values above 0, 160 were
under 5 cm/360 and only 19 more under 8. Counted in, they moved one of the
chart's numbers by more than 5 cm on 17 of the 80 random leaderboards. So a value
under 5 counts as unknown, as a missing one does. There is no upper limit, since
a real 250 can't be told from a wrong one.

**Mixed scenario versions are not mentioned on the page.** An earlier draft
counted the runs from an older version. The maintainer dropped it: "I think the
vast majority of players won't care that scores are set on another version". The
spec has it as a
[known limitation](../../specs/leaderboards.md#known-limitations).

**Telling an open from a pick.** Dash can report the two alike, and the promise
rests on the difference. The page's script turns each change into one action:
an open, a pick, a clear or a refresh.

- The browser stores one value, the last scenario, and the script puts it in the
  dropdown on an open. The action it writes doubles as its note of what it put
  there, in memory only. A value that differs from the note is a pick. A rule
  that compared two stored values fetched on a reload during a slow pick, and in
  a new tab.
- Dash's `persistence` is not used, because it reports a restored value as a pick
  is reported. Neither is `autoSelectOnBlur`, which Run History's dropdown has: it
  picks the highlighted scenario when the player clicks away.
- The page's layout is returned through `dash.remount()`. Without it, coming back
  before the page left for had drawn put the new layout into the components still
  on screen. The note stayed, the dropdown reported the empty value it had been
  given, and the script took that for the player clearing it and forgot the
  scenario.
- The callback that fetches has one input, the action. Dash drops the answer to an
  earlier call of a callback that has been called again, its toast included, and
  that is what keeps a late answer off the screen. A second input would drop a
  pending answer, and fetch again, for something the player didn't ask for.

**No player is named in the cache or the log.** The page doesn't use names, Steam
IDs or countries, so they aren't kept. The text of a validation error quotes the
input, which can be a name or part of a Steam ID, so a response the app can't
read is logged by field and reason alone. The text of an HTTP error quotes the
reason phrase the server sent, so an HTTP error is logged by its status instead.
urllib3 warns about headers it can't parse and quotes them, with the body behind
them when the blank line between is missing, so the app takes that quote out.

**An answer that can't be saved is shown as a failed load.** The error is left to
raise, and the page catches it, as it does any other. It then says
`Couldn't load this leaderboard.` even when an older copy is stored, and opening
the page again draws that copy. The review of
[#498](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/498) asked
for the copy to stay on screen. The maintainer declined on 2026-12-24, as on
2026-12-21 for other caches
([#461](https://github.com/MingoDynasty/Corporate-Serf-Dashboard/pull/461)): their
logs from June to December 2026 hold no save that failed for good.

**Rejected.** A script, which has to be rerun by hand. A chart mode on Run
History, over the player's own runs: the maintainer preferred to "keep it simple
and make it its own page for now".
