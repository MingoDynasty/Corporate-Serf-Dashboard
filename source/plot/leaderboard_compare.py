"""PROTOTYPE: draw every group of a leaderboard on one pair of axes."""

from collections import Counter
from collections.abc import Sequence

import plotly.graph_objs as go
from plotly.subplots import make_subplots

from source.plot.leaderboard_charts import (
    ACCURACY,
    MIN_VALUES_FOR_BANDS,
    SENSITIVITY,
    Figure,
    Histogram,
    _drawn_range,
    _spread,
    _ticks,
    accuracy_histogram,
    format_one_decimal,
    sensitivity_histogram,
)
from source.plot.plot_service import (
    MIDDLE_50_TRACE_NAME,
    MIDDLE_80_TRACE_NAME,
    TYPICAL_SCORE_TRACE_NAME,
    apply_light_dark_mode,
    typical_score_colors,
)

_BAR_FILL = 0.88


def _shares(values: Sequence[float], shape: Histogram) -> dict[float, float]:
    """Return the percentage of players in each bar, by the bar's left edge."""
    counts: Counter[float] = Counter()
    for value in values:
        left = int(value // shape.width) * shape.width
        if value < shape.low:
            left = shape.low - shape.width
        elif value >= shape.high:
            # 100% accuracy belongs to the last bar, a far sensitivity to the
            # end bar.
            left = shape.high if shape.over else shape.high - shape.width
        counts[left] += 1
    return {left: 100 * count / len(values) for left, count in counts.items()}


def comparison(
    groups: Sequence[tuple[str, list[float], list[float]]], color_scheme: str
) -> go.Figure:
    """Draw a row for each group: its accuracies, then its sensitivities.

    The axes are the largest group's, which holds every other. Bars are a
    percentage of the group's players, so groups of any size compare.
    """
    colors = typical_score_colors(color_scheme)
    ink = colors[TYPICAL_SCORE_TRACE_NAME]
    plot = make_subplots(
        rows=len(groups),
        cols=2,
        shared_xaxes=True,
        vertical_spacing=0.055,
        horizontal_spacing=0.06,
    )
    figures: tuple[tuple[int, Figure], ...] = ((1, ACCURACY), (2, SENSITIVITY))
    for column, figure in figures:
        every = [
            accuracies if figure is ACCURACY else sensitivities
            for _label, accuracies, sensitivities in groups
        ]
        largest = max(every, key=len)
        if not largest:
            continue
        shape = (
            accuracy_histogram(largest)
            if figure is ACCURACY
            else sensitivity_histogram(largest)
        )
        highest = 0.0
        for row, values in enumerate(every, start=1):
            label = f"<b>{groups[row - 1][0]}</b> · {len(values):,} known"
            if values:
                shares = _shares(values, shape)
                highest = max(highest, *shares.values())
                plot.add_bar(
                    x=[left + shape.width / 2 for left in shares],
                    y=list(shares.values()),
                    width=shape.width * _BAR_FILL,
                    marker_color="#1c7ed6",
                    hovertemplate="%{y:.1f}% of players<extra></extra>",
                    showlegend=False,
                    row=row,
                    col=column,
                )
            if len(values) >= MIN_VALUES_FOR_BANDS:
                shown = _spread(values)
                for name, left, right in (
                    (MIDDLE_80_TRACE_NAME, shown.p10, shown.p90),
                    (MIDDLE_50_TRACE_NAME, shown.p25, shown.p75),
                ):
                    plot.add_vrect(
                        x0=left,
                        x1=right,
                        fillcolor=colors[name],
                        line_width=0,
                        layer="below",
                        row=row,
                        col=column,
                    )
                plot.add_vline(
                    x=shown.median,
                    line={"color": ink, "width": 2},
                    row=row,
                    col=column,
                )
                label += f" · median {format_one_decimal(shown.median)}{figure.unit}"
            axis = "" if (row, column) == (1, 1) else str(2 * (row - 1) + column)
            plot.add_annotation(
                text=label,
                x=0,
                xref=f"x{axis} domain",
                xanchor="left",
                y=1,
                yref=f"y{axis} domain",
                yanchor="bottom",
                showarrow=False,
                font={"size": 14},
            )
        plot.update_xaxes(
            range=_drawn_range(shape),
            fixedrange=True,
            zeroline=False,
            **_ticks(shape, highest=100 if figure is ACCURACY else float("inf")),
            col=column,
        )
        plot.update_yaxes(
            range=[0, highest * 1.05],
            fixedrange=True,
            ticksuffix="%",
            nticks=4,
            col=column,
        )
        plot.update_xaxes(title=figure.axis_title, row=len(groups), col=column)
    plot.update_layout(
        margin={"l": 50, "r": 20, "t": 30, "b": 50}, font={"size": 13}, bargap=0
    )
    return apply_light_dark_mode(plot, color_scheme)
