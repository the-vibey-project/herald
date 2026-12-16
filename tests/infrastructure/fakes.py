"""Fakes shared by the adapter tests."""

from typing import Any


class FakeResponse:
    def __init__(self, payload: dict[str, Any], headers: dict[str, str] | None = None) -> None:
        self.payload = payload
        self.headers = headers or {}
        self.status_code = 200

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict[str, Any]:
        return self.payload


class Recorder:
    """A requester that records calls and answers from a queue of payloads."""

    def __init__(self, *payloads: dict[str, Any], headers: dict[str, str] | None = None) -> None:
        self.payloads = list(payloads)
        self.headers = headers
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def __call__(self, method: str, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append((method, url, kwargs))
        return FakeResponse(self.payloads.pop(0), self.headers)
