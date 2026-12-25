# Leaderboards

The Leaderboards page shows how a scenario's top 100 players set their scores:
the accuracy and the sensitivity of each, as two histograms and a table. It
works for any scenario whose leaderboard the app knows, needs no KovaaK's
username, and contacts KovaaK's only when the player picks a scenario or presses
Refresh. It names no player and doesn't show the player's own runs.

Statements below describe what the app does today and link the
[decision log](../decision_log/README.md) entry that set them. Rationale lives in
that entry, not here. A statement with no link is an implementation fact that no
decision-log entry governs. What the terms mean is in the
[glossary](../glossary.md#leaderboards), the endpoint is in
[kovaaks_api_notes.md](../kovaaks_api_notes.md#leaderboardscoresglobal), and the
modules are mapped in [architecture.md](../architecture.md).

## The page

- It is at `/leaderboards`, in the navbar after Playlists ([page][page]).
- From the top: the scenario dropdown, with the leaderboard's line and
  **Refresh** beside it, then the Accuracy chart, the Sensitivity chart and the
  table ([page][page]).
- Three columns need a page 1,300 px wide, which is a window of about 1,560 px
  with the navbar open. Under that the table goes under the charts, and under
  820 px the charts go one under the other.
- The dropdown lists every scenario the app has a leaderboard ID for, played or
  not, by name. Those are the bundled benchmarks' scenarios and any the app has
  learned since from the player's account or a position lookup
  ([page][page]). It is searched by typing. Clearing the username takes nothing
  off it.
- Highlighting a scenario and then leaving the field picks nothing.
- The line counts the entries that came, and the leaderboard's players:

  | Entries, players | Line |
  |---|---|
  | 100 of 40,381 | `Top 100 of 40,381 players` |
  | 15 of 28 | `Top 15 of 28 players` |
  | 28 of 28 | `All 28 players` |
  | 1 of 1 | `1 player` |
  | 0 of 0 | `0 players` |

  It goes on with ` · Last updated 3 days ago`, reworded every 30 seconds.

## When it contacts KovaaK's

- **Opening the page never does** ([promise][promise]). That holds for a link, a
  reload, the Back button, a new tab and a new browser session, and whatever the
  browser remembers. The page draws the stored copy however old it is.
- **Picking a scenario** draws the stored copy when it is under a week old, and
  otherwise sends one request.
- **Refresh** always sends one.
- **Clearing the dropdown** sends none. Picking the same scenario after it is a
  pick.
- No request carries a username. A failed connection or a rate limit is tried once
  more, as for every lookup.
- A pick or a Refresh counts as the player's activity, which the
  [percentile worker](scenario_rank.md) makes way for.
- The browser remembers the last scenario, and stores it when the pick is made
  and not when its answer arrives. A remembered scenario the app has no ID for is
  forgotten ([page][page]).

## While it loads, and which answer is drawn

- After a pick, the charts, the table and the line go at once, and `Loading…`
  stands in their place. After a Refresh, what is on screen stays, and the button
  shows that it is working and can't be pressed.
- Only the answer to the player's latest action is drawn. A pick, a Refresh and a
  clear each count as one, a pick drawn from its stored copy included. A late
  answer changes nothing on screen and raises no toast, but a good one is still
  stored ([page][page]).
- Leaving the page is not an action. A Refresh that fails after the player has
  left still gets its toast, as a position refresh does.
- **Refresh** is off only while no scenario is picked.

## What is stored

- One file per leaderboard, `data/cache/leaderboard/top_players/{id}.json`: when
  it was fetched, the player count, and each entry's position, score, accuracy
  and cm/360 as KovaaK's sent them. Medians and ranges are worked out on reading.
- No name, Steam ID or country is stored or logged. A response the app can't read
  is logged by field and reason, with no value, exception text or traceback. An
  error KovaaK's answers with is logged by its HTTP status, without the words that
  came with it ([page][page]).
- A response or a copy whose counts can't be true is refused: more than 100
  entries, more entries than players, no entries on a leaderboard that has
  players, or a player count under 0. A refused response is a failed fetch, and a
  refused copy is no copy. So is a missing or malformed one.
- An answer never replaces the answer to a later request.

## The charts

- An accuracy from 0% to 100% counts, and so does a finite cm/360 of 5 or more.
  Anything else is unknown, a value that isn't a number included, and costs no
  other entry its place ([page][page]).
- **Accuracy** has bars 1 point wide, or 2 or 5 where that would take more than
  35. Its axis covers every value and stays within 0% to 100%.
- **Sensitivity** has bars 5 cm wide, or 10, 20, 50 and so on, until there are at
  most 35 with the end bars. Its axis runs from 10 cm under the 3rd percentile to
  10 cm over the 97th, each rounded outward to a ten, or to a whole bar when bars
  are wider, and never under 0. The values beyond it are counted in one end bar on
  each side, marked such as `<20` and `110+`.
- A bar holds its lower edge and not its upper one. The last accuracy bar also
  holds 100%, and a sensitivity equal to the axis's end is in the end bar. An axis
  is at least five bars long.
- A line marks the median. Two gray bands mark the middle 50% and the middle 80%
  of the known values, those in the end bars included, by the
  [typical score's](typical_score.md) quantile method and in its grays. The median
  is written over its line and each band's limits at its edges, to one decimal.
  With fewer than 10 known values there are bars alone.
- Each chart's legend names its two bands. A click on a name hides that band and
  its two limits, on that chart alone, and another click brings them back. Each
  click acts at once, so a double-click is two clicks and changes nothing. A
  pick, a Refresh or a change of color scheme brings a hidden band back
  ([page][page]).
- When some values are unknown, the axis title says so: `cm/360 · known for 73 of
  100 players`. When all are, the chart's place says that instead.
- Hovering a bar gives its range and its number of players. The charts don't zoom.
- Each chart has a description for a screen reader: how many players the figure is
  known for, its median and its four limits.

## The table

- Position, Score, Accuracy and cm/360 for each entry, best first, sortable by any
  column. Unknown values read `N/A` and sort last in both directions.
- Every cell is in the page, so the browser's own search finds it.

## When there is nothing to draw, or a fetch fails

| State | What the page shows |
|---|---|
| No scenario picked | `Select a scenario to load its leaderboard from KovaaK's.` |
| A remembered scenario with no stored copy | `This leaderboard isn't loaded yet. Click` **Refresh** `to load it.` |
| An empty leaderboard | `This leaderboard has no scores yet.` |
| A failed fetch with no stored copy | `Couldn't load this leaderboard. Click` **Refresh** `to try again.` |
| A failed fetch with a stored copy | The copy, and ` · from cache` at the end of the line |

- A failed Refresh also gets a toast, yellow with a stored copy and red without.
  The next Refresh that works, or a pick, takes it down. A Refresh that works
  needs none, because the line changes to `Last updated just now`. The routing is
  in [notifications.md](notifications.md#routing-policy).

## What the Accuracy chart means

It depends on the scenario, and the page doesn't say so ([page][page]). Inside
the top 100 of the 39 scenarios of Viscose Benchmark S2 Medium, 2026-12-22:

- **On tracking,** accuracy is nearly the score itself. The two correlate at 0.82
  or more on 15 of the 18. The chart shows how far the top is.
- **On one-hit clicking,** accuracy hardly follows score: -0.07 to 0.27 on all 13.
  The width of the bands is the useful part. On CatClick Medium the middle 80%
  runs from 70.9% to 82.0%, so a range of styles reaches the top.
- **Multi-hit switching** sits between, at 0.33 to 0.88.

## Known limitations

- **A leaderboard can mix versions of its scenario,** and the page counts every
  entry the same and doesn't say so. On 5 of the 39 scenarios the top 100 held
  runs from two versions, with 24, 21, 18, 15 and 1 from the older one. On the
  four with 15 or more, the two groups' median accuracy was under 1 point apart.
  Leaving the older runs out moved no accuracy number on a chart by half a point,
  no median sensitivity by 1 cm, and one other sensitivity number by more than 2:
  the 90th percentile on eth Pasu Micro Medium, by 4 cm. How many leaderboards
  outside that benchmark mix versions is not known.
- **On a small leaderboard the top 100 is most of the players,** and the page then
  describes the field and not the best of it. The line gives the size.
- **With a handful of known sensitivities, one far value widens every bar.**
- **An answer that can't be saved is shown as a failed load,** with no charts and,
  on Refresh, the red toast, even when an older copy is stored. Opening the page
  again draws that copy ([page][page]).

[page]: ../decision_log/2026/2026-12-23-a-leaderboards-page-shows-how-a-scenarios-top-100-set-their-scores.md
[promise]: ../decision_log/2026/2026-12-23-without-a-username-the-app-contacts-kovaaks-only-when-asked.md
