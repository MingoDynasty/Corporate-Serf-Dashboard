"""Serve the real app with a mocked search box on the Playlists page.

Scratch only. No tracked file is edited: the page's builders are wrapped after
Dash has imported the page. Run from the worktree's root with CSD_STATE_DIR set.
"""

import runpy
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import dash  # noqa: E402
import dash_mantine_components as dmc  # noqa: E402
from dash import Input, Output, State, clientside_callback, html  # noqa: E402

import source  # noqa: E402

assert Path(source.__file__).resolve().is_relative_to(ROOT), source.__file__

import source.app_shell  # noqa: E402
import source.health  # noqa: E402
from source.kovaaks import data_service  # noqa: E402
from source.kovaaks.playlist_visibility_service import get_shown_playlist_codes  # noqa: E402

BOX = "playlists-overview-quick-filter"
SAMPLES = [
    "Controlsphere",
    "VT DotTS Intermediate S5",
    "voltaic",
    "pasu",
    "KovaaKsPeekingEggplantBfg",
]
HERE = Path(__file__).parent
source.app_shell.APP_INDEX_STRING = source.app_shell.APP_INDEX_STRING.replace(
    "</head>",
    f"<style>{(HERE / 'search.css').read_text(encoding='utf-8')}</style>"
    f"<script>{(HERE / 'search.js').read_text(encoding='utf-8')}</script></head>",
    1,
)


def search_data() -> list[dict]:
    """Build both groups: every loaded playlist, and every scenario in one."""
    shown = get_shown_playlist_codes()
    playlists, holders = [], defaultdict(list)
    for option in data_service.get_playlist_selector_options():
        code = option["value"]
        playlist = data_service.get_playlist_by_code(code)
        kind = (
            "Benchmark" if data_service.is_benchmark_playlist(playlist) else "Playlist"
        )
        playlists.append(
            {
                "value": f"p:{code}",
                "label": option["label"],
                "kind": kind,
                "hidden": code not in shown,
            }
        )
        for name in dict.fromkeys(item.name for item in playlist.scenarios):
            holders[name].append(code)
    scenarios = [
        {"value": f"s:{name}", "label": name, "codes": codes}
        for name, codes in sorted(holders.items(), key=lambda pair: pair[0].casefold())
    ]
    return [
        {"group": "Playlists", "items": playlists},
        {"group": "Scenarios", "items": scenarios},
    ]


def search_box() -> dmc.Autocomplete:
    """Build the box that replaces the page's Filter playlists input."""
    return dmc.Autocomplete(
        id=BOX,
        data=search_data(),
        placeholder="Playlist, scenario, or playlist code",
        size="sm",
        w=420,
        clearable=True,
        maxDropdownHeight=560,
        filter={"function": "mockSearchFilter"},
        renderOption={"function": "mockSearchOption"},
        comboboxProps={"shadow": "md"},
        **{"aria-label": "Search playlists and scenarios"},
    )


def bar() -> html.Div:
    """Build the mockup's own controls, drawn apart from the app."""
    return html.Div(
        [
            html.B("Prototype"),
            html.Span("Type in the box, or try:"),
            *[
                html.Button(
                    text, className="mock-try", type="button", **{"data-try": text}
                )
                for text in SAMPLES
            ],
            html.Span(id="mock-width"),
        ],
        id="mock-bar",
    )


def patch_page() -> None:
    """Swap the filter box in, and put every playlist's row in the table."""
    page = next(
        module
        for name, module in list(sys.modules.items())
        if name.endswith("pages.playlists")
        and hasattr(module, "load_playlist_overview_rows")
    )
    build = page.build_playlist_overview_rows
    # Hidden rows are always sent, and the browser leaves them out unless Show
    # hidden is on or a picked scenario asks for them.
    page.build_playlist_overview_rows = lambda **kwargs: build(
        **{**kwargs, "include_hidden": True}
    )
    # This copy has no username, and the line saying so is not part of the design.
    page._username_unset_status = lambda: []
    entry = next(
        item for item in dash.page_registry.values() if item["path"] == "/playlists"
    )
    layout = entry["layout"]

    def layout_with_search(**kwargs):
        stack = layout(**kwargs)
        for group in stack.children:
            inner = getattr(group, "children", None)
            if not isinstance(inner, list) or not getattr(inner[0], "children", None):
                continue
            if getattr(inner[0].children[0], "id", None) == BOX:
                inner[0].children[0] = search_box()
                inner[0].children.insert(
                    1, dmc.Text("", id="mock-readout", size="sm", c="dimmed")
                )
                break
        else:
            raise AssertionError("the filter box was not found")
        stack.children.append(bar())
        return stack

    entry["layout"] = layout_with_search
    clientside_callback(
        "(value, shown, rows, data) => window.mockSearch.apply(value || '', !!shown, rows, data)",
        Output("mock-bar", "title"),
        Input(BOX, "value"),
        Input("playlists-overview-show-hidden", "checked"),
        Input("playlists-overview-grid", "rowData"),
        State(BOX, "data"),
    )


_register = source.health.register_health_endpoint


def register_and_patch(server):
    """Patch the page once the app has imported it, then carry on as usual."""
    _register(server)
    patch_page()


source.health.register_health_endpoint = register_and_patch
sys.argv = ["source/app.py"]
runpy.run_path(str(ROOT / "source" / "app.py"), run_name="__main__")
