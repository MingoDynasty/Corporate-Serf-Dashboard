"""The Run Data Points preferences restyle the cached figure and nothing else.

Point size and color are appearance, so they hang off the cheap callback that
themes the figure the page already built and cached -- never off
``generate_graph``, which rereads scenario data and rebuilds overlays. These
tests pin that split, the two controls' persisted layout
defaults, and the fallbacks that keep an unrecognized preference from breaking
the graph. The page is Run History, which hosts the Chart options panel.
"""

import json
import re
from datetime import date, datetime
from pathlib import Path

import dash
import dash_mantine_components as dmc
import plotly.graph_objs as go
import pytest

dash.Dash(__name__, use_pages=True, pages_folder="")

from dash._callback import GLOBAL_CALLBACK_MAP  # noqa: E402

from source.components import chart_options, scenario_selection  # noqa: E402
from source.kovaaks.data_models import RunData  # noqa: E402
from source.pages import run_history  # noqa: E402
from source.plot.plot_service import (  # noqa: E402
    NEW_PB_TRACE_NAME,
    POINT_SIZE_PRESET_PX,
    RUN_DATA_POINT_TRACE_NAME,
    RUNS_BELOW_VIEW_NOTE_NAME,
    RUNS_BELOW_VIEW_TRACE_NAME,
    RunPointContext,
    apply_light_dark_mode,
    fit_score_axis_to_most_runs,
    generate_empty_plot,
    generate_score_vs_run_plot,
    generate_score_vs_sensitivity_plot,
    generate_score_vs_time_plot,
    generated_point_color,
)

IDS = run_history.CHART_OPTIONS_IDS
APPEARANCE_INPUT_IDS = {IDS.point_size, IDS.point_color}
STYLESHEET = Path(__file__).resolve().parents[1] / "assets" / "stylesheet.css"


def _context(runs):
    """Give figure-builder tests a single-session context."""
    return {
        run: RunPointContext(
            session_number=index,
            runs_ago=len(runs) - index,
            session_total=len(runs),
            session_name="Oct 10, 12:00 PM",
        )
        for index, run in enumerate(runs, 1)
    }


def _walk_components(component):
    yield component
    children = getattr(component, "children", None)
    if children is None:
        return
    if isinstance(children, (list, tuple)):
        for child in children:
            yield from _walk_components(child)
        return
    yield from _walk_components(children)


@pytest.fixture
def components(monkeypatch) -> dict:
    """Render the page without touching disk and index the tree by component id."""
    monkeypatch.setattr(
        scenario_selection, "get_visible_playlist_selector_options", lambda: []
    )
    monkeypatch.setattr(scenario_selection, "get_scenario_names", lambda: [])

    return {
        component.id: component
        for component in _walk_components(run_history.layout())
        # A pattern-matching id is a dict, which cannot key this one.
        if isinstance(getattr(component, "id", None), str)
    }


def _run(score: float, hour: int) -> RunData:
    return RunData(
        datetime_object=datetime(2025, 1, 1, hour),
        score=score,
        sens_scale="Overwatch",
        horizontal_sens=2.0,
        scenario="1w4ts",
        accuracy=0.5,
    )


def _two_runs() -> list[RunData]:
    return [_run(100.0, 10), _run(120.0, 11)]


@pytest.fixture(params=["score_vs_run", "score_vs_time", "score_vs_sensitivity"])
def cached_plot(request) -> str:
    """A real cached-plot payload, one per chart mode."""
    runs = _two_runs()
    if request.param == "score_vs_run":
        figure = generate_score_vs_run_plot(
            runs,
            1,
            "1w4ts",
            False,
            [],
            False,
            (),
            date(2025, 1, 2),
            run_context=_context(runs),
        )
    elif request.param == "score_vs_time":
        figure = generate_score_vs_time_plot(
            runs,
            "1w4ts",
            False,
            [],
            False,
            (),
            run_context=_context(runs),
        )
    else:
        figure = generate_score_vs_sensitivity_plot(
            runs,
            "1w4ts",
            False,
            [],
            False,
            run_context=_context(runs),
        )
    return figure.to_json()


@pytest.fixture
def starred_plot() -> str:
    """A cached Score vs Time payload whose second run set a new PB."""
    runs = _two_runs()
    figure = generate_score_vs_time_plot(
        runs,
        "1w4ts",
        False,
        [],
        False,
        {runs[1]},
        run_context=_context(runs),
    )
    return figure.to_json()


def _run_trace(figure: go.Figure):
    return next(
        trace for trace in figure.data if trace.name == RUN_DATA_POINT_TRACE_NAME
    )


def _new_pb_trace(figure: go.Figure):
    return next(trace for trace in figure.data if trace.name == NEW_PB_TRACE_NAME)


def test_run_data_points_group_sits_between_score_axis_and_score_threshold(
    components,
):
    panel = components[IDS.panel]

    titles = [
        component.children
        for component in _walk_components(panel)
        if isinstance(component, dmc.Title)
    ]

    assert titles == ["Overlays", "Score Axis", "Run Data Points", "Score Threshold"]


def test_point_controls_are_mounted_with_the_defaults_persistence_relies_on(
    components,
):
    # Dash persistence is keyed by component id, and changing a layout default
    # silently wipes every value the browser already stored under it. Default
    # and an empty color are also what "leave the figure alone" means.
    size = components[IDS.point_size]
    color = components[IDS.point_color]

    assert size.value == "Default"
    assert size.data == ["Small", "Default", "Large"]
    assert size.fullWidth is True
    assert size.persistence is True

    assert color.value == ""
    assert color.label == "Point color"
    assert color.placeholder == "Default"
    assert color.persistence is True

    assert components[IDS.point_color_default].children == "Use default"


def test_empty_point_color_field_previews_the_generated_color(components):
    # Mantine paints the preview of an empty ColorInput white, so the field
    # carries each theme's generated color as a custom property and the
    # stylesheet repaints the swatch from the active theme's while the
    # placeholder shows. The Python side names the hooks; this holds the CSS
    # to the same names.
    field = next(
        component
        for component in _walk_components(components[IDS.panel])
        if chart_options.POINT_COLOR_FIELD_CLASS in getattr(component, "className", "")
    )

    assert IDS.point_color in [getattr(child, "id", None) for child in field.children]
    assert field.style == {
        "--point-color-default-light": generated_point_color("light"),
        "--point-color-default-dark": generated_point_color("dark"),
    }

    css = re.sub(r"\s+", " ", STYLESHEET.read_text(encoding="utf-8"))
    swatch = (
        f".{chart_options.POINT_COLOR_FIELD_CLASS}:has(input:placeholder-shown)"
        " .mantine-ColorInput-colorPreview .mantine-ColorSwatch-colorOverlay"
    )
    assert (
        f"{swatch} {{ background-color: var(--point-color-default-light) !important; }}"
        in css
    )
    assert (
        f':root[data-mantine-color-scheme="dark"] {swatch}'
        " { background-color: var(--point-color-default-dark) !important; }"
    ) in css


def test_generated_run_points_take_the_theme_template_colorway(cached_plot):
    # The run trace is the figure's first and carries no color of its own, so
    # Plotly draws it in the first colorway entry of whichever template the
    # theme applies. That entry is what the empty field previews, per theme.
    figure = go.Figure(json.loads(cached_plot))
    assert figure.data[0].name == RUN_DATA_POINT_TRACE_NAME
    assert figure.data[0].marker.color is None

    expected = {"light": "#228be6", "dark": "#1971c2"}
    for color_scheme in ("light", "dark"):
        themed = chart_options.apply_graph_appearance(
            color_scheme, cached_plot, "Default", ""
        )
        assert _run_trace(themed).marker.color is None
        assert themed.layout.template.layout.colorway[0] == expected[color_scheme]
        assert generated_point_color(color_scheme) == expected[color_scheme]


def test_point_color_offers_the_curated_swatches_on_one_row(components):
    color = components[IDS.point_color]

    assert color.swatches == [
        "#1c7ed6",
        "#0c8599",
        "#099268",
        "#2b8a3e",
        "#d9480f",
        "#f03e3e",
        "#be4bdb",
        "#e64980",
    ]
    # The component's own default is seven per row, which would strand the
    # eighth swatch on a row of its own.
    assert color.swatchesPerRow == len(color.swatches)
    # Hex keeps alpha out of the feature; the eyedropper waits for a v2.
    assert color.format == "hex"
    assert color.withEyeDropper is False
    # The open dropdown covers Use default, and picking a swatch is a
    # finished choice.
    assert color.closeOnColorSwatchClick is True


def test_point_size_is_named_by_its_own_visible_label(components):
    # SegmentedControl has no Mantine label slot, so the visible text becomes
    # the control's accessible name by reference rather than by proximity.
    size = components[IDS.point_size].to_plotly_json()["props"]
    wrapper = next(
        component
        for component in _walk_components(components[IDS.panel])
        if isinstance(component, dmc.InputWrapper)
    )

    assert wrapper.label == "Point size"
    assert wrapper.labelElement == "div"
    assert wrapper.labelProps["id"] == size["aria-labelledby"] == IDS.point_size_label


def test_default_size_and_empty_color_leave_the_cached_figure_untouched(
    cached_plot,
):
    styled = chart_options.apply_graph_appearance(
        "light", cached_plot, "Default", ""
    ).to_json()
    themed_only = apply_light_dark_mode(
        go.Figure(json.loads(cached_plot)), "light"
    ).to_json()

    assert styled == themed_only


def test_size_and_color_reach_the_run_trace_in_every_chart_mode(cached_plot):
    figure = chart_options.apply_graph_appearance(
        "dark", cached_plot, "Large", "#f03e3e"
    )

    run_trace = _run_trace(figure)
    assert run_trace.marker.size == POINT_SIZE_PRESET_PX["Large"]
    assert run_trace.marker.color == "#f03e3e"

    # Appearance is not analysis: the axes and the trace names the legend and
    # hover labels read from stay the ones generate_graph produced.
    untouched = chart_options.apply_graph_appearance("dark", cached_plot, "Default", "")
    assert figure.layout.xaxis.title.text == untouched.layout.xaxis.title.text
    assert figure.layout.yaxis.title.text == untouched.layout.yaxis.title.text
    assert [trace.name for trace in figure.data] == [
        trace.name for trace in untouched.data
    ]


def test_point_size_sizes_the_new_pb_stars_and_default_leaves_them_generated(
    starred_plot,
):
    sizes = {
        point_size: _new_pb_trace(
            chart_options.apply_graph_appearance("light", starred_plot, point_size, "")
        ).marker.size
        for point_size in ("Small", "Default", "Large")
    }

    assert sizes == {"Small": 9, "Default": 12, "Large": 16}

    # Default writes nothing: the 12 is the size the figure was generated with.
    styled = chart_options.apply_graph_appearance(
        "light", starred_plot, "Default", ""
    ).to_json()
    themed_only = apply_light_dark_mode(
        go.Figure(json.loads(starred_plot)), "light"
    ).to_json()
    assert styled == themed_only


def test_point_color_changes_the_run_points_and_never_the_new_pb_stars(starred_plot):
    for color_scheme in ("light", "dark"):
        # The stars' own gold, which a player is free to give the run points.
        figure = chart_options.apply_graph_appearance(
            color_scheme, starred_plot, "Large", "#fab005"
        )

        assert _run_trace(figure).marker.color == "#fab005"
        stars = _new_pb_trace(figure)
        assert stars.marker.symbol == "star"
        assert stars.marker.color == "#fab005"
        assert stars.marker.line.color == "#5f3d00"
        assert stars.marker.line.width == 1
        assert stars.hovertemplate == _run_trace(figure).hovertemplate


@pytest.fixture
def fitted_plot() -> str:
    """A cached payload whose first run is below the fitted view."""
    runs = [
        RunData(
            datetime_object=datetime(2025, 1, 1, 10, minute),
            score=10.0 if minute == 0 else 100.0 + minute % 2,
            sens_scale="Overwatch",
            horizontal_sens=2.0,
            scenario="1w4ts",
            accuracy=0.5,
        )
        for minute in range(30)
    ]
    figure = generate_score_vs_run_plot(
        runs, 1, "1w4ts", False, [], False, (), date(2025, 1, 2),
        run_context=_context(runs),
    )  # fmt: skip
    fit_score_axis_to_most_runs(figure, _run_trace(figure).ids, show_all_ranks=False)
    assert figure.data[-1].name == RUNS_BELOW_VIEW_TRACE_NAME
    return figure.to_json()


@pytest.mark.parametrize("color_scheme", ["light", "dark"])
@pytest.mark.parametrize("point_size", ["Small", "Default", "Large"])
def test_a_fitted_views_arrows_take_the_run_points_color_and_keep_their_size(
    fitted_plot, color_scheme, point_size
):
    """An arrow isn't the figure's first trace, so left alone it gets another color."""
    default, chosen = (
        chart_options.apply_graph_appearance(
            color_scheme, fitted_plot, point_size, color
        ).data[-1]
        for color in ("", "#f03e3e")
    )

    assert default.marker.color == generated_point_color(color_scheme)
    assert chosen.marker.color == "#f03e3e"
    assert default.marker.size == chosen.marker.size == 11


def test_a_restyled_figure_keeps_its_fitted_view(fitted_plot):
    """A theme or point change restyles the cached figure and never refits it."""
    cached = json.loads(fitted_plot)

    styled = json.loads(
        chart_options.apply_graph_appearance(
            "dark", fitted_plot, "Large", "#f03e3e"
        ).to_json()
    )

    assert styled["layout"]["yaxis"] == cached["layout"]["yaxis"]
    assert styled["layout"]["yaxis"]["autorange"] is False
    assert styled["layout"]["meta"] == cached["layout"]["meta"]
    assert styled["layout"]["margin"] == cached["layout"]["margin"] == {"b": 112}
    (note,) = styled["layout"]["annotations"]
    assert note["name"] == RUNS_BELOW_VIEW_NOTE_NAME
    assert styled["data"][-1]["ids"] == cached["data"][-1]["ids"]


def test_a_figure_with_no_new_pb_trace_passes_through_the_star_sizing(cached_plot):
    figure = chart_options.apply_graph_appearance("light", cached_plot, "Large", "")

    assert [trace.name for trace in figure.data] == [RUN_DATA_POINT_TRACE_NAME]
    assert _run_trace(figure).marker.size == POINT_SIZE_PRESET_PX["Large"]


def test_unusable_preferences_fall_back_to_the_generated_appearance(cached_plot):
    base = chart_options.apply_graph_appearance(
        "light", cached_plot, "Default", ""
    ).to_json()

    for size, color in (("Enormous", "not-a-color"), (None, None), ("", "#12")):
        assert (
            chart_options.apply_graph_appearance(
                "light", cached_plot, size, color
            ).to_json()
            == base
        )


def _assert_placeholder_figure(figure) -> None:
    placeholder = go.Figure(figure)

    assert not placeholder.layout.annotations
    assert placeholder.layout.paper_bgcolor == "rgba(0,0,0,0)"
    assert placeholder.layout.plot_bgcolor == "rgba(0,0,0,0)"
    assert placeholder.layout.dragmode is False
    assert placeholder.layout.xaxis.visible is False
    assert placeholder.layout.yaxis.visible is False


def test_graph_theme_callback_falls_back_to_initial_placeholder():
    figure = chart_options.apply_graph_appearance("light", None, "Default", "")

    _assert_placeholder_figure(figure)
    assert figure.layout.template.layout.paper_bgcolor == "#ffffff"


def test_placeholder_and_empty_figures_tolerate_every_persisted_preference():
    empty = generate_empty_plot("No runs to plot", "Nothing here yet.").to_json()

    for plot_json in (None, "", empty):
        for size in ("Small", "Default", "Large", "Enormous"):
            for color in ("", "#1c7ed6", "not-a-color"):
                figure = chart_options.apply_graph_appearance(
                    "dark", plot_json, size, color
                )

                assert isinstance(figure, go.Figure)
                assert not any(
                    trace.name == RUN_DATA_POINT_TRACE_NAME for trace in figure.data
                )


def test_theme_switches_keep_an_explicit_color_and_leave_default_generated(
    cached_plot,
):
    for color_scheme in ("light", "dark"):
        explicit = _run_trace(
            chart_options.apply_graph_appearance(
                color_scheme, cached_plot, "Small", "#099268"
            )
        )
        assert explicit.marker.color == "#099268"
        assert explicit.marker.size == POINT_SIZE_PRESET_PX["Small"]

    # Default leaves the trace's own color alone (none, so the theme template
    # colors it at render), so the two themes differ only where the base
    # figure does.
    default = [
        _run_trace(
            chart_options.apply_graph_appearance(
                color_scheme, cached_plot, "Default", ""
            )
        ).marker.color
        for color_scheme in ("light", "dark")
    ]
    base_color = _run_trace(go.Figure(json.loads(cached_plot))).marker.color
    assert default == [base_color, base_color]


def test_use_default_clears_the_color_and_ignores_a_phantom_click():
    assert chart_options.clear_point_color(1) == ""
    # Under DashProxy a callback can fire once on page load with no click.
    assert chart_options.clear_point_color(None) is dash.no_update
    assert chart_options.clear_point_color(0) is dash.no_update


def test_appearance_preferences_never_reach_the_expensive_graph_callback():
    inputs = {
        key: {entry["id"] for entry in spec["inputs"]}
        for key, spec in GLOBAL_CALLBACK_MAP.items()
        if key in {f"{IDS.cached_plot}.data", f"{IDS.graph}.figure"}
    }

    figure_inputs = inputs.pop(f"{IDS.graph}.figure")
    assert APPEARANCE_INPUT_IDS <= figure_inputs

    # The callback that writes cached-plot is the one that rereads scenario
    # data and rebuilds the overlays.
    (generate_graph_inputs,) = inputs.values()
    assert not APPEARANCE_INPUT_IDS & generate_graph_inputs
