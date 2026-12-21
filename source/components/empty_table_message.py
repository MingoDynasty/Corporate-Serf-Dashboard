"""Say inside a table why it has no rows.

The reason goes where the rows would be. The status line over a table is for
data that its rows are missing or still loading.
"""

from dash import Patch, html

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
