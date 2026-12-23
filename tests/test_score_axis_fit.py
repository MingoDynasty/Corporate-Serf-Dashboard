"""The rule that fits a chart's score axis to most of its runs, as a pure function.

What it does to a figure is in ``tests/test_run_history_chart.py``.
"""

import random
import statistics

import pytest

from source.plot.score_axis_fit import ScoreAxisFit, fit_score_axis


def _level(count: int) -> list[float]:
    """Return ``count`` steady scores, 100 and 101 in turn."""
    return [100.0 + index % 2 for index in range(count)]


def test_a_far_lower_early_run_goes_below_a_view_padded_by_5_percent():
    fit = fit_score_axis([1.0, *_level(30)], held=[101.0, 95.0])

    # From the threshold line at 95 to the PB at 101, and 0.3 on each side.
    assert fit == ScoreAxisFit(
        bottom=pytest.approx(94.7), top=pytest.approx(101.3), hidden=[0]
    )


@pytest.mark.parametrize(("count", "fits"), [(20, False), (21, True)])
def test_a_chart_of_only_the_newest_20_runs_is_always_whole(count, fits):
    fit = fit_score_axis([1.0, *_level(count - 1)], held=[])

    assert (fit is not None) is fits


@pytest.mark.parametrize(("count", "hidden"), [(100, None), (101, [0, 1])])
def test_the_lowest_1_percent_may_go_rounded_up(count, hidden):
    """Of 100 runs one may go, and with two low ones the other holds the view."""
    fit = fit_score_axis([1.0, 2.0, *_level(count - 2)], held=[])

    assert (fit and fit.hidden) == hidden


def test_a_run_just_past_the_padding_can_go_along_with_a_far_lower_one():
    """The gain is judged with both gone, so the nearer run needs none of its own."""
    scores = [1.0, 98.5, *_level(99)]

    fit = fit_score_axis(scores, held=[110.0])

    assert fit is not None
    assert fit.hidden == [0, 1]
    # On its own it would not have been worth a fit.
    assert fit_score_axis(scores[1:], held=[110.0]) is None


@pytest.mark.parametrize(("low", "fits"), [(15.0, True), (14.9, False)])
def test_the_range_has_to_get_15_percent_narrower(low, fits):
    """Without the run at 0, the range is 100 less whatever holds the bottom."""
    fit = fit_score_axis([0.0, *[100.0] * 30], held=[low])

    assert (fit is not None) is fits


def test_the_newest_20_runs_never_go():
    steady = _level(40)

    twentieth = [*steady[:21], 1.0, *steady[:19]]
    twenty_first = [*steady[:20], 1.0, *steady[:20]]

    assert fit_score_axis(twentieth, held=[]) is None
    assert fit_score_axis(twenty_first, held=[]) is not None


def test_a_run_that_ties_one_that_stays_is_never_hidden():
    """One of 32 may go, and the tie is at the same height, so neither does."""
    assert fit_score_axis([1.0, 1.0, *_level(30)], held=[]) is None


@pytest.mark.parametrize("allowed", [95.0, 96.0])
def test_a_run_allowed_to_go_stays_when_it_is_not_under_the_edge(allowed):
    """Exactly on the bottom edge, and inside the padding, are both in view.

    The view runs from 100 to 200 and is padded to 95. The run far below goes.
    """
    scores = [0.0, allowed, 200.0, *[100.0] * 99]

    fit = fit_score_axis(scores, held=[])

    assert fit is not None
    assert fit.bottom == 95.0
    assert fit.hidden == [0]


def test_a_view_of_no_height_is_no_fit():
    assert fit_score_axis([5.0] * 30, held=[5.0]) is None
    # One low run, and with the threshold line off everything else is level.
    assert fit_score_axis([1.0, *[100.0] * 30], held=[100.0]) is None


@pytest.mark.parametrize("height", [2.0, 10.0])
def test_a_band_or_line_that_reaches_down_holds_the_view_open(height):
    """What isn't drawn isn't passed in, and then holds nothing."""
    scores = [1.0, *_level(30)]

    assert fit_score_axis(scores, held=[height]) is None
    assert fit_score_axis(scores, held=[]) is not None


def test_a_height_over_the_runs_is_the_top():
    fit = fit_score_axis([1.0, *_level(30)], held=[], rank_lines=[110.0])

    assert fit is not None
    assert fit.top == pytest.approx(110.5)


def test_a_far_lower_rank_neither_holds_the_view_nor_causes_the_fit():
    steady = _level(30)

    # It goes out of view with the run.
    fit = fit_score_axis([1.0, *steady], held=[], rank_lines=[50.0])
    assert fit is not None
    assert fit.bottom > 50.0
    # A run just under the rest isn't worth a fit, whatever rank is under it.
    near = [99.9, *steady]
    assert fit_score_axis(near, held=[], rank_lines=[]) is None
    assert fit_score_axis(near, held=[], rank_lines=[1.0]) is None


def test_show_all_ranks_holds_every_rank():
    scores = [1.0, *_level(30)]

    assert fit_score_axis(scores, [], [2.0, 50.0], show_all_ranks=True) is None
    # The view then reaches the lowest rank and no further.
    fit = fit_score_axis(scores, [], [50.0], show_all_ranks=True)
    assert fit is not None
    assert fit.bottom == pytest.approx(50.0 - 0.05 * 51.0)


def test_a_view_that_would_hold_no_accuracy_target_is_turned_down():
    scores, ranks = [1.0, *_level(30)], [50.0, 100.5]

    assert fit_score_axis(scores, [], ranks, accuracy_targets=[50.0]) is None
    assert fit_score_axis(scores, [], ranks, accuracy_targets=[50.0, 100.5])


def _random_chart(rng: random.Random) -> tuple[list[float], list[float], list[float]]:
    """Return random scores, with the lines and bands they give, and a ladder."""
    count = rng.choice((21, 25, 60, 100, 101, 230))
    middle = rng.uniform(50, 900)
    spread = middle * rng.choice((0.002, 0.01, 0.05, 0.15))
    scores = [round(rng.gauss(middle, spread), 1) for _ in range(count)]
    for index in rng.sample(range(count), rng.randint(0, 4)):
        scores[index] = round(middle * rng.uniform(0.05, 0.98), 1)
    held = [line for line in (max(scores), 0.95 * max(scores)) if rng.random() < 0.8]
    if rng.random() < 0.7:
        for index in range(9, count, 5):
            window = sorted(scores[max(0, index - 19) : index + 1])
            tenth = len(window) // 10
            held += [window[tenth], statistics.median(window), window[-1 - tenth]]
    ranks = [middle * rng.uniform(0.2, 1.4) for _ in range(rng.randint(0, 6))]
    return scores, held, ranks


def test_the_fits_promises_hold_together_on_random_charts():
    rng = random.Random(20261223)
    fitted = 0
    for _ in range(4000):
        scores, held, ranks = _random_chart(rng)
        every_rank = rng.random() < 0.25
        targets = [rank for rank in ranks if rng.random() < 0.3]
        fit = fit_score_axis(scores, held, ranks, targets, show_all_ranks=every_rank)
        if fit is None:
            continue
        fitted += 1
        in_view = [*held, *(ranks if every_rank else [])]
        hidden, newest = set(fit.hidden), len(scores) - 20
        allowed = -(-len(scores) // 100)

        assert fit.hidden == [i for i, s in enumerate(scores) if s < fit.bottom]
        assert 1 <= len(hidden) <= allowed
        assert max(hidden) < newest
        assert all(scores[i] <= sorted(scores)[allowed - 1] for i in hidden)
        assert min([*in_view, max(scores)]) >= fit.bottom
        assert max([*scores, *held, *ranks]) <= fit.top
        assert fit.top > fit.bottom
        assert not targets or max(targets) >= fit.bottom
        whole = max([*scores, *held, *ranks]) - min([*scores, *in_view])
        assert (fit.top - fit.bottom) / 1.1 <= 0.85 * whole + 1e-9
    # Enough of them to mean something.
    assert fitted > 500
