"""Logging helpers for KovaaK's API request failures."""

import logging
import re

import requests
from urllib3.exceptions import HeaderParsingError

# ``str(exc)`` for requests/urllib3 failures embeds the prepared URL with its
# query string, and the response-derived summary below carries ``response.url``
# for the same reason. Both are leaks for a request whose parameters are user
# data the app never persists, because ``data/logs/debug.log`` ships with bug
# reports.
_QUERY_STRING_PATTERN = re.compile(r"\?\S*")

# The two ``http.client`` errors whose text quotes the line the server sent.
_QUOTING_ERROR_PATTERN = re.compile(r"\b(BadStatusLine|UnknownProtocol)\(")


def request_exception_summary(
    exc: requests.RequestException,
    *,
    redact_query: bool = False,
) -> str:
    """Return a concise description for expected request failures.

    The server's own words can hold anything, a player's name included. So an
    HTTP error is described by its status and the address the app asked for,
    without the reason phrase or a redirect's target.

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
        first = exc.response.history[0] if exc.response.history else exc.response
        status = f"HTTP {exc.response.status_code} for {first.url}"
        if isinstance(exc, requests.HTTPError):
            return status
        # A redirect loop, whose status alone would read as one redirect.
        return f"{exc.__class__.__name__}: {status}"

    details = str(exc)
    if quoting := _QUOTING_ERROR_PATTERN.search(details):
        return f"{exc.__class__.__name__}: {quoting[1]}"
    return details or exc.__class__.__name__


def strip_unparsed_headers(record: logging.LogRecord) -> bool:
    """Take the server's text out of urllib3's warning about broken headers.

    A filter for the ``urllib3.connection`` logger. The warning quotes whatever
    didn't parse, which is the body when the blank line before it is missing,
    and a leaderboard's body names players. Its URL carries the query string,
    and its traceback repeats the quote.
    """
    if record.exc_info and isinstance(record.exc_info[1], HeaderParsingError):
        record.msg = "Couldn't parse the headers of a response"
        record.args = ()
        record.exc_info = None
    return True
