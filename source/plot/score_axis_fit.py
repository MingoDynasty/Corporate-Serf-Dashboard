"""Decide whether a chart's score axis can leave a far lower run out of view.

One far lower run, usually an early attempt, can stretch the score axis until
every other run sits in a thin band. The rule here says which runs may go below
the view, and only answers when that gives the rest noticeably more room. It
takes heights and gives back heights: it knows nothing of figures, and
``plot_service.fit_score_axis_to_most_runs`` applies its answer to one. The
behavior is specified in ``docs/specs/run_history.md`` under The chart.
"""

from collections.abc import Sequence
from typing import NamedTuple

# These four are judgments and not settings. The Fit to most runs switch's help
# text states the first three, so a change here changes that text too.
#
# The runs the typical score counts. A run must not vanish as it lands, either.
NEWEST_RUNS_KEPT = 20
# One run in this many may go, rounded up: the lowest 1%.
PLOTTED_RUNS_PER_HIDDEN_RUN = 100
# How much narrower the range of scores shown has to get.
SMALLEST_GAIN = 0.15
# The room left under and over what is in view, as a share of its height. The
# zoom refit in ``assets/homeGraphZoomFit.js`` pads by the same share.
PADDING = 0.05


class ScoreAxisFit(NamedTuple):
    """A view of the score axis that leaves at least one run below it."""

    bottom: float
    top: float
    # Places in the scores the rule was given. These are every run whose score
    # is under ``bottom`` and no other, so whatever counts or marks the hidden
    # runs takes them from here and never compares again.
    hidden: list[int]


def fit_score_axis(
    scores: Sequence[float],
    held: Sequence[float],
    rank_lines: Sequence[float] = (),
    accuracy_targets: Sequence[float] = (),
    *,
    show_all_ranks: bool = False,
) -> ScoreAxisFit | None:
    """Return the view that fits most runs, or ``None`` to show every run as usual.

    ``scores`` are the plotted runs' in the order they were played, since the
    newest runs never go. ``held`` is every other height drawn that has to
    stay in view: the typical score's line and bands, and the PB and threshold
    lines. ``rank_lines`` always count at the top, and at the bottom only with
    ``show_all_ranks``. Without it a far lower rank neither holds the view open
    nor counts as something the fit gains by leaving out.

    ``accuracy_targets`` are the heights of the ones drawn. A view that would
    leave out every one of them is turned down, because the chart gives a
    reason whenever it has targets on and none to show.
    """
    if len(scores) <= NEWEST_RUNS_KEPT:
        return None
    allowed = -(-len(scores) // PLOTTED_RUNS_PER_HIDDEN_RUN)
    lowest = sorted(range(len(scores)), key=lambda place: scores[place])[:allowed]
    first_kept = len(scores) - NEWEST_RUNS_KEPT
    may_go = {place for place in lowest if place < first_kept}

    held_low = [*held, *(rank_lines if show_all_ranks else ())]
    low = min(
        [score for place, score in enumerate(scores) if place not in may_go] + held_low
    )
    top = max([*scores, *held, *rank_lines])
    height = top - low
    height_with_every_run = top - min([*scores, *held_low])
    # With no height left there is nothing to make easier to read, and a view
    # of no height can't be drawn.
    if height <= 0 or height > (1 - SMALLEST_GAIN) * height_with_every_run:
        return None

    bottom = low - PADDING * height
    if accuracy_targets and max(accuracy_targets) < bottom:
        return None
    # Being under the edge is the only test. A run that was allowed to go can
    # still be inside the padding, and is then in view.
    hidden = [place for place, score in enumerate(scores) if score < bottom]
    # Only a smaller gain than the padding could leave none.
    if not hidden:
        return None
    return ScoreAxisFit(bottom, top + PADDING * height, hidden)
