"""Draw the Leaderboards page's two histograms.

Each counts a leaderboard's top players by one figure, their accuracy or their
sensitivity, and carries its own numbers: the median over its line, and the
limits of the middle 50% and the middle 80% at their edges. The rules are in
``docs/specs/leaderboards.md``.
"""

import itertools
import math
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from decimal import Decimal
from statistics import quantiles
from typing import Any, NamedTuple

import plotly.graph_objs as go

from source.kovaaks.typical_score import Spread, spread
from source.plot.plot_service import (
    MIDDLE_50_TRACE_NAME,
    MIDDLE_80_TRACE_NAME,
    TYPICAL_SCORE_TRACE_NAME,
    apply_light_dark_mode,
    generate_empty_plot,
    typical_score_colors,
)

MAX_BARS = 35
MIN_BARS = 5
# With fewer known values the bars are drawn alone.
MIN_VALUES_FOR_BANDS = 10

# The three rows of numbers over the bars.
_ROW_PX = 28
_NUMBER_ROWS = 3
# Between a band's edge and the limit written beside it.
_LIMIT_GAP_PX = 5
_TITLE_PX = 48
# Wide enough for the longest number, which hangs past the plot when its edge
# is at the end of the axis: the 90th percentile at 100%, or half the median's
# label.
_SIDE_MARGIN_PX = 78
_BAR_FILL = 0.88
# The figure is built on the server, which never learns how wide it is drawn,
# so the axis is labeled for the narrowest chart the page lays out.
_MAX_TICKS = 7


@dataclass(frozen=True)
class Figure:
    """What sets the accuracy chart apart from the sensitivity chart.

    ``unit`` follows every number. ``unit_in_words`` follows a number or a
    range in the chart's description, for a unit the chart itself leaves to
    its axis title.
    """

    title: str
    axis_title: str
    unit: str
    unit_in_words: str
    none_known: str


ACCURACY = Figure(
    title="Accuracy",
    axis_title="Accuracy (%)",
    unit="%",
    unit_in_words="",
    none_known="No usable accuracy is available for these players.",
)
SENSITIVITY = Figure(
    title="Sensitivity",
    axis_title="cm/360",
    unit="",
    unit_in_words=" cm/360",
    none_known="No usable sensitivity is available for these players.",
)


class Bar(NamedTuple):
    """One bar: its lower edge, how many players it holds, and their range."""

    left: int
    players: int
    text: str


class Histogram(NamedTuple):
    """The bars that hold a player, and the axis they stand on.

    The axis runs from ``low`` to ``high``. ``under`` and ``over`` are whether
    an end bar beyond each counts the values past it.
    """

    bars: tuple[Bar, ...]
    low: int
    high: int
    width: int
    under: bool
    over: bool


def _at_least_five_bars(
    low: int, high: int, width: int, highest: float = math.inf
) -> tuple[int, int]:
    """Lengthen an axis at both ends until it is five bars long."""
    while high - low < MIN_BARS * width:
        if high + width <= highest:
            high += width
        if high - low < MIN_BARS * width and low >= width:
            low -= width
    return low, high


def accuracy_histogram(values: Sequence[float]) -> Histogram:
    """Count accuracies, in percent, on an axis that covers every one."""
    for width in (1, 2, 5):
        low = int(min(values) // width) * width
        high = min(100, int(max(values) // width) * width + width)
        if high - low <= MAX_BARS * width:
            break
    low, high = _at_least_five_bars(low, high, width, highest=100)
    # The last bar holds 100% as well as its lower edge.
    counts = Counter(min(int(value // width) * width, high - width) for value in values)
    return Histogram(
        tuple(
            Bar(
                left,
                count,
                f"{left}% to 100%"
                if left + width == 100
                else f"{left}% to under {left + width}%",
            )
            for left, count in sorted(counts.items())
        ),
        low,
        high,
        width,
        under=False,
        over=False,
    )


def _sensitivity_widths() -> Iterator[int]:
    """Yield 5, then 10, 20, 50, 100 and so on."""
    yield 5
    for power in itertools.count(1):
        for digit in (1, 2, 5):
            yield digit * 10**power


def sensitivity_histogram(values: Sequence[float]) -> Histogram:
    """Count sensitivities, with the far ones in an end bar on each side.

    The axis holds the 3rd to the 97th percentile with 10 cm to spare, so a
    few far values can't flatten the chart.
    """
    percentiles = quantiles(
        [Decimal(str(value)) for value in values], n=100, method="inclusive"
    )
    third, ninety_seventh = percentiles[2], percentiles[96]
    for width in _sensitivity_widths():
        step = max(width, 10)
        low = max(0, math.floor((third - 10) / step) * step)
        high = math.ceil((ninety_seventh + 10) / step) * step
        ends = (min(values) < low) + (max(values) >= high)
        if high - low + ends * width <= MAX_BARS * width:
            break
    low, high = _at_least_five_bars(low, high, width)
    under = sum(value < low for value in values)
    over = sum(value >= high for value in values)
    counts = Counter(
        int(value // width) * width for value in values if low <= value < high
    )
    bars = [
        Bar(left, count, f"{left:,} to under {left + width:,} cm/360")
        for left, count in sorted(counts.items())
    ]
    if under:
        bars.insert(0, Bar(low - width, under, f"Under {low:,} cm/360"))
    if over:
        bars.append(Bar(high, over, f"{high:,} cm/360 or more"))
    return Histogram(tuple(bars), low, high, width, under > 0, over > 0)


def format_one_decimal(value: float) -> str:
    """Write a number to one decimal, a half rounding up."""
    # The inner round strips float noise that would land a half under its
    # rounding point, as ``format_percent`` does.
    return f"{math.floor(round(value * 10, 6) + 0.5) / 10:,.1f}"


def _players(count: int) -> str:
    return f"{count:,} player" if count == 1 else f"{count:,} players"


def describe(figure: Figure, values: Sequence[float], player_count: int) -> str:
    """Say in words what a chart shows, for a screen reader.

    ``values`` is the known ones among ``player_count`` players.
    """
    if not values:
        return figure.none_known
    if len(values) == player_count:
        text = f"{figure.title} of {_players(player_count)}."
    else:
        text = f"{figure.title}, known for {len(values)} of {_players(player_count)}."
    if len(values) < MIN_VALUES_FOR_BANDS:
        return text
    shown = _spread(values)

    def number(value: float) -> str:
        return format_one_decimal(value) + figure.unit

    words = figure.unit_in_words
    return (
        f"{text} Median {number(shown.median)}{words}."
        f" Middle 50%: {number(shown.p25)} to {number(shown.p75)}{words}."
        f" Middle 80%: {number(shown.p10)} to {number(shown.p90)}{words}."
    )


def _spread(values: Sequence[float]) -> Spread:
    return spread([Decimal(str(value)) for value in values])


def leaderboard_histogram(
    figure: Figure,
    values: Sequence[float],
    player_count: int,
    color_scheme: str,
) -> go.Figure:
    """Draw one figure's histogram for a color scheme.

    ``values`` is the known ones among ``player_count`` players. With none, the
    chart says so in place of its bars.
    """
    if not values:
        return apply_light_dark_mode(
            generate_empty_plot(figure.title, figure.none_known), color_scheme
        )
    histogram = (
        accuracy_histogram(values)
        if figure is ACCURACY
        else sensitivity_histogram(values)
    )
    plot = go.Figure(
        go.Bar(
            x=[bar.left + histogram.width / 2 for bar in histogram.bars],
            y=[bar.players for bar in histogram.bars],
            width=histogram.width * _BAR_FILL,
            customdata=[bar.text for bar in histogram.bars],
            hovertemplate="%{customdata}<br><b>Players</b>: %{y}<extra></extra>",
            hoverlabel={"font_size": 16},
            showlegend=False,
        )
    )
    axis_title = figure.axis_title
    if len(values) < player_count:
        axis_title += f" · known for {len(values)} of {_players(player_count)}"
    plot.update_layout(
        title={
            "text": figure.title,
            "yref": "container",
            "y": 1,
            "yanchor": "top",
            # Puts the title on the legend's line.
            "pad": {"t": 8},
        },
        font={"size": 14},
        margin={
            "l": _SIDE_MARGIN_PX,
            "r": _SIDE_MARGIN_PX,
            "t": _TITLE_PX + _NUMBER_ROWS * _ROW_PX,
            "b": 60,
        },
        legend={
            "orientation": "h",
            "x": 1,
            "xanchor": "right",
            "yref": "container",
            "y": 1,
            "yanchor": "top",
            # The page leaves no time for a double-click, and plotly shows a
            # tip that offers one unless it is off here.
            "itemdoubleclick": False,
        },
        xaxis={
            "title": axis_title,
            "range": _drawn_range(histogram),
            "fixedrange": True,
            "zeroline": False,
            **_ticks(histogram, highest=100 if figure is ACCURACY else math.inf),
        },
        yaxis={"title": "Players", "rangemode": "tozero", "fixedrange": True},
    )
    if max(bar.players for bar in histogram.bars) <= 10:
        # plotly.js would put ticks at half a player.
        plot.update_yaxes(dtick=1)
    if len(values) >= MIN_VALUES_FOR_BANDS:
        _add_spread(plot, _spread(values), figure.unit, color_scheme)
    return apply_light_dark_mode(plot, color_scheme)


def _drawn_range(histogram: Histogram) -> tuple[float, float]:
    """Return the axis's ends with its end bars and a little air."""
    air = 0.3 * histogram.width
    return (
        histogram.low - (histogram.width if histogram.under else 0) - air,
        histogram.high + (histogram.width if histogram.over else 0) + air,
    )


def _ticks(histogram: Histogram, highest: float) -> dict[str, Any]:
    """Label round values on the axis, and each end bar at its middle.

    A round value too near an end bar's label to be written beside it is left
    out.
    """
    left, right = _drawn_range(histogram)
    step = next(
        step
        for step in itertools.chain((1, 2), _sensitivity_widths())
        if (right - left) / step <= _MAX_TICKS
    )
    ends: dict[float, str] = {}
    if histogram.under:
        ends[histogram.low - histogram.width / 2] = f"<{histogram.low:,}"
    if histogram.over:
        ends[histogram.high + histogram.width / 2] = f"{histogram.high:,}+"
    first = math.ceil(max(left, 0) / step) * step
    ticks: dict[float, str] = {
        tick: f"{tick:,}"
        for tick in range(first, math.floor(min(right, highest)) + 1, step)
        if all(abs(tick - end) > 0.8 * step for end in ends)
    }
    labels = sorted((ticks | ends).items())
    return {
        "tickvals": [at for at, _text in labels],
        "ticktext": [text for _at, text in labels],
    }


def _add_spread(plot: go.Figure, shown: Spread, unit: str, color_scheme: str) -> None:
    """Draw the two bands, the median's line, and the numbers over them.

    Each band rises over the plot to its own row of numbers, and the median's
    line to the row over both. A band's two limits are written outward from
    its edges, so no two numbers can run into each other however narrow the
    band is.

    A click on a band's legend entry hides everything in its legend group, so
    all of the band is in it, its limits included.
    """
    colors = typical_score_colors(color_scheme)
    ink = colors[TYPICAL_SCORE_TRACE_NAME]
    for name, left, right, row in (
        (MIDDLE_80_TRACE_NAME, shown.p10, shown.p90, 1),
        (MIDDLE_50_TRACE_NAME, shown.p25, shown.p75, 2),
    ):
        for part in (_IN_THE_PLOT, _over_the_plot(row)):
            plot.add_shape(
                type="rect",
                x0=left,
                x1=right,
                fillcolor=colors[name],
                line_width=0,
                layer="below",
                legendgroup=name,
                **part,
            )
        for edge, side in ((left, "left"), (right, "right")):
            text = format_one_decimal(edge) + unit
            _add_limit(plot, name, edge, side, row, text, ink)
    for part in (_IN_THE_PLOT, _over_the_plot(2)):
        plot.add_shape(
            type="line",
            x0=shown.median,
            x1=shown.median,
            line={"color": ink, "width": 2},
            **part,
        )
    plot.add_annotation(
        x=shown.median,
        xanchor="center",
        y=1,
        yref="paper",
        yshift=2.5 * _ROW_PX,
        yanchor="middle",
        text=f"<b>Median: {format_one_decimal(shown.median)}{unit}</b>",
        showarrow=False,
        font={"size": 18, "color": ink},
    )
    # A shape's own legend entry has the shape's border, and a band has none.
    # So each entry is a trace with no points.
    for name in (MIDDLE_50_TRACE_NAME, MIDDLE_80_TRACE_NAME):
        plot.add_scatter(
            x=[None],
            y=[None],
            mode="markers",
            name=name,
            legendgroup=name,
            marker={
                "symbol": "square",
                "size": 14,
                "color": colors[name],
                "line": {"width": 1, "color": ink},
            },
            hoverinfo="skip",
        )


_IN_THE_PLOT: dict[str, Any] = {"yref": "paper", "y0": 0, "y1": 1}


def _over_the_plot(rows: int) -> dict[str, Any]:
    """Place a shape from the plot's top edge up over ``rows`` rows of numbers."""
    return {
        "yref": "paper",
        "ysizemode": "pixel",
        "yanchor": 1,
        "y0": 0,
        "y1": rows * _ROW_PX,
    }


def _add_limit(  # noqa: PLR0913
    plot: go.Figure,
    band: str,
    edge: float,
    side: str,
    row: int,
    text: str,
    color: str,
) -> None:
    """Write a band's limit in its row over the plot, outward from the edge.

    The limit is the label of an empty shape: an annotation can't be in a
    legend group, and would stay when a click hides its band.
    """
    low, high = plot.layout.xaxis.range
    left = side == "left"
    plot.add_shape(
        type="rect",
        # A place on the paper, because plotly cuts a shape on the x axis off
        # at the plot's edge, and a limit can hang past it.
        xref="paper",
        xsizemode="pixel",
        xanchor=(float(edge) - low) / (high - low),
        x0=-_LIMIT_GAP_PX if left else 0,
        x1=0 if left else _LIMIT_GAP_PX,
        yref="paper",
        ysizemode="pixel",
        yanchor=1,
        y0=(row - 1) * _ROW_PX,
        y1=row * _ROW_PX,
        line_width=0,
        legendgroup=band,
        label={
            "text": text,
            "textposition": f"middle {side}",
            "xanchor": "right" if left else "left",
            "padding": 0,
            "font": {"size": 15, "color": color},
        },
    )
