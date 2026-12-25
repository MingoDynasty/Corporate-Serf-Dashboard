"""Test the two histograms' rules on named edges and on generated data."""

import math
import random
import re
from statistics import median

import pytest

# Registers the Mantine figure templates the charts are drawn with.
import source.components.chart_options  # noqa: F401
from source.plot.leaderboard_charts import (
    ACCURACY,
    SENSITIVITY,
    accuracy_histogram,
    describe,
    format_one_decimal,
    leaderboard_histogram,
    sensitivity_histogram,
)


def _in_words(text, value):
    """Decide from a bar's words alone whether a value belongs in it."""
    ends = [
        float(end.replace(",", "")) for end in re.findall(r"\d[\d,]*(?!\d*/)", text)
    ]
    if text.startswith("Under"):
        return value < ends[0]
    if text.endswith("or more"):
        return value >= ends[0]
    if "under" in text:
        return ends[0] <= value < ends[1]
    return ends[0] <= value <= ends[1]


def _check(histogram, values, *, highest):
    """Hold a histogram to the rules every one follows, whatever its values."""
    words = [re.sub(r" ?cm/360", "", bar.text) for bar in histogram.bars]
    for bar, text in zip(histogram.bars, words, strict=True):
        assert bar.players == sum(_in_words(text, value) for value in values), bar
    assert sum(bar.players for bar in histogram.bars) == len(values)
    low, high, width = histogram.low, histogram.high, histogram.width
    assert 0 <= low < high <= highest
    assert (high - low) % width == low % width == 0
    assert high - low >= 5 * width
    assert (high - low) // width + histogram.under + histogram.over <= 35
    assert histogram.under == any(value < low for value in values)
    assert histogram.over == (highest == math.inf and max(values) >= high)


def _generated(seed):
    draw = random.Random(seed)
    count = draw.choice([1, 2, 3, 9, 10, 11, 28, 100])
    places = draw.choice([0, 1, 3])
    return draw, count, places


@pytest.mark.parametrize("seed", range(300))
def test_every_accuracy_is_in_exactly_one_bar(seed):
    draw, count, places = _generated(seed)
    middle, spread = draw.uniform(0, 100), draw.choice([0, 0.01, 1, 5, 30])
    values = [
        min(100.0, max(0.0, round(draw.gauss(middle, spread), places)))
        for _ in range(count)
    ]
    _check(accuracy_histogram(values), values, highest=100)


@pytest.mark.parametrize("seed", range(300))
def test_every_sensitivity_is_in_exactly_one_bar(seed):
    draw, count, places = _generated(seed)
    middle, spread = draw.uniform(1.7, 6), draw.choice([0, 0.05, 0.4, 1.5, 6])
    values = [
        max(5.0, round(draw.lognormvariate(middle, spread), places))
        for _ in range(count)
    ]
    _check(sensitivity_histogram(values), values, highest=math.inf)


def _bars(histogram):
    return {bar.text: bar.players for bar in histogram.bars}


def test_the_last_accuracy_bar_holds_100_percent():
    histogram = accuracy_histogram([99.0, 99.999, 100.0, 98.999])
    assert _bars(histogram) == {"98% to under 99%": 1, "99% to 100%": 3}
    assert (histogram.low, histogram.high) == (95, 100)


def test_accuracies_at_both_ends_of_the_scale():
    histogram = accuracy_histogram([0.0] * 3 + [100.0] * 2)
    assert _bars(histogram) == {"0% to under 5%": 3, "95% to 100%": 2}


def test_a_value_on_an_edge_is_in_the_bar_over_it():
    assert _bars(accuracy_histogram([76.999, 77.0, 77.999, 78.0])) == {
        "76% to under 77%": 1,
        "77% to under 78%": 2,
        "78% to under 79%": 1,
    }
    assert _bars(sensitivity_histogram([49.99, 50.0, 54.99, 55.0])) == {
        "45 to under 50 cm/360": 1,
        "50 to under 55 cm/360": 2,
        "55 to under 60 cm/360": 1,
    }


@pytest.mark.parametrize(
    ("low", "high", "width"), [(60, 94.5, 1), (60, 95, 2), (20, 90, 5)]
)
def test_accuracy_bars_widen_past_35(low, high, width):
    assert accuracy_histogram([low, high]).width == width


def test_everyone_at_100_cm_or_more_is_in_the_bar_from_100():
    """An earlier mockup counted them in the bar under it."""
    histogram = sensitivity_histogram([100.0] * 30)
    assert _bars(histogram) == {"100 to under 105 cm/360": 30}
    # With enough lower values to end the axis at 100, they are the end bar.
    values = [60.0] * 97 + [89.9] * 2 + [100.0] * 3
    histogram = sensitivity_histogram(values)
    assert histogram.high == 100
    assert _bars(histogram)["100 cm/360 or more"] == 3


def test_a_sensitivity_at_the_axiss_end_is_in_the_end_bar():
    values = [20.0] + [50.0] * 98 + [60.0]
    histogram = sensitivity_histogram(values)
    assert (histogram.low, histogram.high, histogram.over) == (40, 65, False)
    values = [19.0] + [50.0] * 97 + [65.0, 64.9]
    assert _bars(sensitivity_histogram(values)) == {
        "Under 40 cm/360": 1,
        "50 to under 55 cm/360": 97,
        "60 to under 65 cm/360": 1,
        "65 cm/360 or more": 1,
    }


@pytest.mark.parametrize(
    ("extra", "under", "over"),
    [
        ([], False, False),
        ([5.0], True, False),
        ([400.0], False, True),
        ([5.0, 400.0], True, True),
    ],
    ids=["neither", "under", "over", "both"],
)
def test_end_bars_come_only_where_a_value_is_beyond_the_axis(extra, under, over):
    histogram = sensitivity_histogram([50.0] * 60 + [70.0] * 60 + extra)
    assert (histogram.under, histogram.over) == (under, over)


def test_34_bars_and_an_end_bar_on_both_sides_go_to_10_cm():
    values = [5.0] + [90.0] * 4 + [160.0] * 90 + [235.0] * 4 + [300.0]
    histogram = sensitivity_histogram(values)
    # In 5 cm bars this axis is 34 long, and the end bars make it 36.
    assert (histogram.high - histogram.low) // 5 + 2 > 35
    assert histogram.width == 10
    assert histogram.under
    assert histogram.over


def test_one_far_value_among_ten_widens_every_bar():
    histogram = sensitivity_histogram([50.0] * 9 + [5_000.0])
    assert histogram.width == 200
    assert _bars(histogram) == {
        "0 to under 200 cm/360": 9,
        "3,800 cm/360 or more": 1,
    }


def _texts(plot):
    return [annotation.text for annotation in plot.layout.annotations]


def _limits(plot):
    """Return the shapes that carry a band's limits, in the order drawn."""
    return [shape for shape in plot.layout.shapes if shape.label.text]


def _numbers(plot):
    return [shape.label.text for shape in _limits(plot)] + _texts(plot)


@pytest.mark.parametrize("seed", range(40))
def test_the_numbers_on_the_chart_match_a_second_calculation(seed):
    draw = random.Random(seed)
    values = [
        round(draw.uniform(5, 200), 3) for _ in range(draw.choice([10, 11, 28, 100]))
    ]
    ordered = sorted(values)

    def at(share):
        place = (len(ordered) - 1) * share
        under = ordered[math.floor(place)]
        return under + (ordered[math.ceil(place)] - under) * (place % 1)

    plot = leaderboard_histogram(SENSITIVITY, values, len(values), "light")
    shown = [float(re.sub(r"[^\d.]", "", text)) for text in _numbers(plot)]
    wanted = [at(0.1), at(0.9), at(0.25), at(0.75), median(values)]
    assert shown == pytest.approx(wanted, abs=0.0501)


def test_the_bands_come_with_the_tenth_known_value():
    nine = leaderboard_histogram(ACCURACY, [77.0] * 9, 9, "light")
    assert not nine.layout.annotations
    assert not nine.layout.shapes
    assert [trace.type for trace in nine.data] == ["bar"]
    ten = leaderboard_histogram(ACCURACY, [77.0] * 10, 10, "light")
    assert _numbers(ten) == ["77.0%"] * 4 + ["<b>Median: 77.0%</b>"]
    assert [trace.name for trace in ten.data[1:]] == ["Middle 50%", "Middle 80%"]


def test_a_limit_is_written_outward_from_its_edge():
    plot = leaderboard_histogram(ACCURACY, [90.0] * 5 + [100.0] * 95, 100, "light")
    low, high = plot.layout.xaxis.range
    limits = _limits(plot)
    assert [limit.label.text for limit in limits] == ["100.0%"] * 4
    for limit, side in zip(limits, ["left", "right"] * 2, strict=True):
        # The label's far end is at the side of the shape that is off the band.
        assert limit.label.textposition == f"middle {side}"
        assert limit.label.xanchor == {"left": "right", "right": "left"}[side]
        assert (limit.x0 < 0) if side == "left" else (limit.x1 > 0)
        assert low + limit.xanchor * (high - low) == pytest.approx(100)


def test_a_bands_legend_entry_hides_all_of_it_and_nothing_else():
    plot = leaderboard_histogram(ACCURACY, [70.0 + n for n in range(20)], 20, "light")
    assert plot.layout.legend.itemclick is None
    for entry in plot.data[1:]:
        assert entry.legendgroup == entry.name
        group = [s for s in plot.layout.shapes if s.legendgroup == entry.name]
        assert [bool(shape.label.text) for shape in group] == [False] * 2 + [True] * 2
    # The median's line stays, whichever band goes.
    assert [s.type for s in plot.layout.shapes if not s.legendgroup] == ["line"] * 2


def test_the_axis_says_how_many_are_known():
    values = [50.0] * 73
    plot = leaderboard_histogram(SENSITIVITY, values, 100, "light")
    assert plot.layout.xaxis.title.text == "cm/360 · known for 73 of 100 players"
    plot = leaderboard_histogram(SENSITIVITY, values, 73, "light")
    assert plot.layout.xaxis.title.text == "cm/360"
    plot = leaderboard_histogram(ACCURACY, [77.0] * 97, 100, "light")
    assert plot.layout.xaxis.title.text == "Accuracy (%) · known for 97 of 100 players"
    assert plot.layout.yaxis.title.text == "Players"


def test_end_bars_are_labeled_in_place_of_a_tick():
    values = [5.0] + [30.0] * 30 + [60.0] * 38 + [100.0] * 30 + [400.0]
    ticks = leaderboard_histogram(SENSITIVITY, values, 100, "light").layout.xaxis
    assert ticks.ticktext[0] == "<20"
    assert ticks.ticktext[-1] == "110+"
    assert "20" not in ticks.ticktext
    assert "110" not in ticks.ticktext


def test_with_nothing_known_the_chart_says_so_in_place():
    for figure, text in (
        (ACCURACY, "No usable accuracy is available for these players."),
        (SENSITIVITY, "No usable sensitivity is available for these players."),
    ):
        plot = leaderboard_histogram(figure, [], 100, "dark")
        assert not plot.data
        assert text in _texts(plot)
        assert describe(figure, [], 100) == text


def test_the_descriptions():
    values = [70.0 + n / 10 for n in range(101)][:100]
    assert describe(ACCURACY, values, 100) == (
        "Accuracy of 100 players. Median 75.0%. Middle 50%: 72.5% to 77.4%."
        " Middle 80%: 71.0% to 78.9%."
    )
    assert describe(SENSITIVITY, values, 120) == (
        "Sensitivity, known for 100 of 120 players. Median 75.0 cm/360."
        " Middle 50%: 72.5 to 77.4 cm/360. Middle 80%: 71.0 to 78.9 cm/360."
    )
    assert describe(ACCURACY, [77.0] * 9, 9) == "Accuracy of 9 players."
    assert describe(ACCURACY, [77.0], 1) == "Accuracy of 1 player."
    assert (
        describe(SENSITIVITY, [50.0], 12) == "Sensitivity, known for 1 of 12 players."
    )


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (77.25, "77.3"),
        (77.35, "77.4"),
        (100, "100.0"),
        (5_000, "5,000.0"),
        (0.04, "0.0"),
    ],
)
def test_a_half_rounds_up(value, text):
    assert format_one_decimal(value) == text


def test_the_bands_take_the_color_schemes_grays():
    light, dark = (
        leaderboard_histogram(ACCURACY, [77.0, 80.0] * 10, 20, scheme)
        for scheme in ("light", "dark")
    )
    assert light.layout.shapes[0].fillcolor == "rgba(52, 58, 64, 0.07)"
    assert dark.layout.shapes[0].fillcolor == "rgba(222, 226, 230, 0.07)"
    assert light.layout.template != dark.layout.template
