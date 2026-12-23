# 2026-12-22: A Newly Selected Scenario's Run List Starts At Its Top

Status: Accepted

Selecting another scenario on Run History now shows its run list from the top,
where its latest sessions are. Before, the list kept how far down the last
scenario's list had been scrolled, so the new one could open months back.
Playing on, loading older sessions, and the All scenarios view still leave the
list where it is.

**Direction.** The maintainer, 2026-12-22, asked for steps that show the
problem, and chose the fix over leaving it: "Start at top".

**Why now.** The grid keeps its scroll offset over new rows
(`suppressScrollOnNewData`), so that a run that lands doesn't move what the
player is reading. The same held for another scenario's rows. It hardly showed
while the next scenario arrived mostly closed, with little to scroll. Now that
[Expand all carries to the next scenario](2026-12-22-expand-all-and-collapse-all-set-how-the-run-lists-sessions-start.md),
its list is as long as the last one. On the maintainer's history, from 5,000px
down one scenario's list, the next one opened on a session of Sep 26, and its
latest runs, of Dec 8, were out of sight above. With the script before that
change, the same steps left it 153px down.

**The rule.** Under This scenario, rows of another scenario than the one
before show from the top, whatever selected it: the dropdowns, a link, or
Follow. Every other change to the rows keeps the offset: a run that lands with
Follow off, a run on the same scenario, older sessions, and the score
threshold. With Follow on, a run that lands still scrolls the list to its top,
as it did. All scenarios lists the same rows whatever is selected, so a name
pressed there doesn't move it.

This replaces "scroll position stay as chosen" in
[2026-10-23](2026-10-23-run-history-highlights-the-selected-scenarios-latest-run.md)
for a change of scenario under This scenario. The list still doesn't scroll to
reach the highlighted run.

**What it costs.** Going back to the first scenario starts at its top too. The
offset was not a kept place before either. In the same check, going back
landed on a session of Dec 6, 2025, and the list had been left on Nov 28, 2025.

**How it is held.** The rows' model names the scenario its rows are of, or
none under All scenarios, and the list's script compares it with the last
model's.
