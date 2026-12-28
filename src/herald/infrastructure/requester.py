"""The HTTP function every adapter takes, so tests can pass a fake (vibey's ``Http``)."""

from collections.abc import Callable
from typing import Any

from vibey.infrastructure.bootstrap.controllers.http import Http

Requester = Callable[..., Any]

#: One session for the process, built on first use. Zero retries: see ``publish_request``.
_STATE: dict[str, Any] = {}


def publish_request(method: str, url: str, **kwargs: Any) -> Any:
    """Send one request through vibey's hardened client, with NO automatic retries.

    A module-level function because ``Requester`` is a plain callable that tests replace.
    vibey's default session retries POST on 500, 502, 503 and 504. A webhook or a post has no
    idempotency key, so a retry after a 502 that did create the post would publish it twice.
    Retrying is the ledger's job: it records the failure and decides at the next run.
    """
    if "session" not in _STATE:
        _STATE["session"] = Http.build_session(total_retries=0)
    return Http.request_with_retry(method, url, session=_STATE["session"], **kwargs)


#: What the composition root passes to every publisher and to the local model.
DEFAULT_REQUESTER: Requester = publish_request
