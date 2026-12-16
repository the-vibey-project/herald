"""One place that turns what an operator typed for a Mastodon instance into a base URL."""


def instance_base_url(value: str) -> str:
    """Return ``https://host`` for ``mastodon.social``, ``https://host/`` or a full URL.

    A module-level function because two adapters (publishing and metrics) share it and neither
    owns it. Operators type the bare hostname, and a request to ``host/api`` has no scheme.
    """
    text = value.strip().rstrip("/")
    return text if "://" in text else f"https://{text}"
