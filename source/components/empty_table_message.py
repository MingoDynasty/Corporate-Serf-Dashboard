"""Say inside a table why it has no rows.

The reason goes where the rows would be. The status line over a table is for
data that its rows are missing or still loading.
"""

from typing import Any

from dash import Input, Output, Patch, State, clientside_callback, html

# The renderer in ``assets/dashAgGridComponentFunctions.js``, named in a
# table's ``noRowsOverlayComponent`` grid option.
EMPTY_TABLE_COMPONENT = "EmptyTableMessage"


def empty_table_message(*message: str | html.B) -> Patch:
    """Return the grid options update that sets a table's reason for no rows.

    The reason is a parameter of the app's own component, not AG Grid's
    ``noRows`` text. AG Grid 35.3 leaves that text as it was when it changes
    while on screen, and it can't show a control's name in bold.
    """
    options = Patch()
    options["noRowsOverlayComponentParams"] = {"message": list(message)}
    return options


def _announcer_id(grid_id: str) -> str:
    return f"{grid_id}-empty-reason"


def empty_table_announcer(grid_id: str) -> html.Div:
    """Build the live region that tells a screen reader why a table is empty.

    It belongs to the page and not to the grid. AG Grid has a live region of
    its own and writes to it late, on timers the app can't reach, so a reason
    written there could replace a newer message or be replaced by one. It is in
    the page before it says anything: a live region added with its text already
    in it is not read out.
    """
    live_region: dict[str, Any] = {"aria-live": "polite"}
    return html.Div(
        id=_announcer_id(grid_id),
        className="visually-hidden",
        role="status",
        **live_region,
    )


def register_empty_table_announcer(grid_id: str) -> None:
    """Register the callback that fills a table's announcer.

    It says the reason ``empty_table_message`` set while the table has no rows,
    and nothing once it has some. Call once per grid, at import.
    """
    clientside_callback(
        """
        (rows, options) => {
            if (!rows || rows.length) return "";
            const params = (options || {}).noRowsOverlayComponentParams || {};
            return params.message || "";
        }
        """,
        Output(_announcer_id(grid_id), "children"),
        Input(grid_id, "rowData"),
        State(grid_id, "dashGridOptions"),
    )
