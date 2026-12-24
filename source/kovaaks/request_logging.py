"""Logging helpers for KovaaK's API request failures."""

import re
from http.client import BadStatusLine

import requests

# ``str(exc)`` for requests/urllib3 failures embeds the prepared URL with its
# query string, and the response-derived summary below carries ``response.url``
# for the same reason. Both are leaks for a request whose parameters are user
# data the app never persists, because ``data/logs/debug.log`` ships with bug
# reports.
_QUERY_STRING_PATTERN = re.compile(r"\?\S*")


def request_exception_summary(
    exc: requests.RequestException,
    *,
    redact_query: bool = False,
) -> str:
    """Return a concise description for expected request failures.

    An HTTP error is described by its status, never by the reason phrase the
    server sent with it, which can hold anything, a player's name included.

    ``redact_query`` replaces any query string in the summary with a
    placeholder, for callers whose request parameters must stay out of the log.
    """
    summary = _summarize(exc)
    if redact_query:
        return _QUERY_STRING_PATTERN.sub("?<redacted>", summary)
    return summary


def _summarize(exc: requests.RequestException) -> str:
    # ``is not None``, because a response with an error status is falsy.
    if exc.response is not None:
        return f"HTTP {exc.response.status_code} for {exc.response.url}"

    details = str(exc)
    if BadStatusLine.__name__ in details:
        # The text goes on to quote the line the server sent.
        return f"{exc.__class__.__name__}: {BadStatusLine.__name__}"
    return details or exc.__class__.__name__
