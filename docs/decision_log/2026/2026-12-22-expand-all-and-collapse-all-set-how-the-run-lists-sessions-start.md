# 2026-12-22: Expand All And Collapse All Set How The Run List's Sessions Start

Status: Accepted

Pressing Expand all or Collapse all on Run History now decides how sessions
start in the scenarios you select next, and not only in the one on screen.
Before, the next scenario arrived with some sessions open and some closed, so
the button had to be pressed again. The browser remembers the choice for each
of the list's two views. A list whose button is never pressed behaves as it
did.

**Direction.** The maintainer, 2026-12-22: "When I select a different
scenario, sometimes I have to manually click 'Collapse All' or 'Uncollapse
All'. Is there a graceful way to handle this situation? Does it make sense
for the 'collapse' setting to persist across different scenarios?" The
maintainer asked for a consult by `claude-fable-5-2` before going on, and
chose the version below, which `claude-opus-5-6` and the consult both ended
at: "Build it".

**What was wrong.** A press opened or closed the sessions loaded at that
moment and left nothing behind it. Open rows are held by session, and a
session row has one id under every scenario played in it. So the next
scenario showed the sessions it shared with the last one as the press left
them, and the rest closed. After Collapse all the reverse held: a session
opened earlier, and not listed when the button was pressed, was still open
when its scenario was selected again. Over the maintainer's last 30 sessions,
147 of 173 scenario switches would have left a mix after Expand all. That
count is from stats file names with a 30-minute gap, not the app's own
session split.

**The rules.**

- **The button sets how the view's sessions start.** A session follows the
  choice when the view first lists it, whether a scenario or **Show older
  sessions** brought it in. A press also opens or closes every session the
  view has listed since the page was drawn, the ones under other scenarios
  included.
- **Only the button sets it.** A scenario played in one session arrives with
  every session open, and its button reads Collapse all. Read from the rows,
  that would expand the next scenario unasked.
- **A row opened or closed one at a time stays as it was left,** under every
  scenario that lists its session, until the next press. This is the rule of
  [2026-10-12](2026-10-12-the-run-list-is-a-second-column-beside-the-chart.md)
  that a row the player closed is not reopened by a later change of scenario.
- **The browser remembers the choice, one for each view,** as it does the
  view switch and the Columns menu. The page is drawn again whenever it is
  left and opened, as from a playlist table's scenario link, so a choice kept
  for one drawing would hold from the dropdown and fail from the link. A press
  replaces its own view's choice in what the browser holds at that moment, and
  not in the copy its tab read when it was drawn, which would undo what another
  tab had set for the other view.
- **A press is for the view the switch shows, and does what the button reads.**
  That holds while the view's rows are on their way: just after a change of
  view, and for up to a second after the page is drawn, when the button reads
  **Expand all**. The rows arrive as the press left them. Turning the button off
  until they are in would flash it gray on every visit.
- **What opens on its own still opens.** After Collapse all, the first row
  opens when the page is drawn again, and a run that lands opens its rows. A
  session's count opens its session, and the PB card's **Open run** the PB's.
  The maintainer kept the first of these on 2026-12-23, after review asked for
  a remembered **Collapse all** to close the first row too: "Leave it opening
  for now", to be looked at again after some use. The button reads **Collapse
  all** only once every session is open, so a press is mostly the way back from
  **Expand all**, and closing the first row on every later visit would leave no
  way back to a list with only the newest session open. It would also hide the
  runs just played from a player who opens the page to see them. Moving to it
  later needs no change to what is stored: the browser keeps **Collapse all**
  as its own value, apart from a button never pressed.
- **Before the first press nothing changes.** The first session is open and
  the rest are closed.

Which rows are open is still never remembered. What the browser keeps is the
last press and no row.

**How it is held.** `assets/runHistoryList.js` keeps, for each view, the ids
of the sessions it has listed, beside the set of open rows. A session not
listed before is added to the open rows if the choice says so. Every place
that reads whether a row is open is unchanged. The choice is in a `dcc.Store`
with local storage, which the script writes at a press and the rows'
clientside callback takes as state. No server callback takes it.

**Checked.** The script, driven outside the page by random sequences of 40
steps (scenario and view changes, presses, single rows, older sessions, runs
landing, jumps, Open run, and the page drawn again), 10,000 sequences to a
kind:

- With no press, or with one list that never changes, it showed what the
  script before it showed, at every step.
- With every kind of step, it never left a session closed after Expand all or
  open after Collapse all that no later step had changed. The script before
  it did in 4,573 of the 10,000.

`tests/test_run_history_expand_browser.py` holds the rules on the real page.

**Alternatives not taken.**

- **Every scenario arrives clean, with single rows reset at a change of
  scenario.** It was the first recommendation. It contradicts the 2026-10-12
  rule, and it changes the list for a player who never presses the button.
- **The choice kept until the page is left.** A smaller step that fails from a
  playlist table's link.
- **Expanded for everyone from the start.** Nobody asked for it, and it moves
  every player's list.
- **Opening the newest session that holds the scenario,** in place of the
  newest session, when the button was never pressed. 82 of the 86 scenarios
  in those 30 sessions were not played in the newest one, so they arrive with
  no run showing. It is a separate question, about what a list shows and not
  about the button.
