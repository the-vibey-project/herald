"""AWS Signature Version 4, which Cloudflare R2 uses for its S3-compatible API."""

import hashlib
import hmac
from urllib.parse import quote


def _hmac(key: bytes, message: str) -> bytes:
    return hmac.new(key, message.encode(), hashlib.sha256).digest()


def sign(
    *,
    method: str,
    path: str,
    headers: dict[str, str],
    payload_sha256: str,
    amz_date: str,
    region: str,
    service: str,
    access_key: str,
    secret_key: str,
) -> str:
    """Return the ``Authorization`` header value for one request.

    A module-level function because signing is pure arithmetic on its inputs, with no state
    to hold, so a class would only wrap one method. ``headers`` must hold every header that
    is signed (at least ``host`` and ``x-amz-date``), with lower-case names.
    """
    names = sorted(headers)
    canonical = "\n".join(
        [
            method,
            quote(path, safe="/-_.~"),
            "",  # no query string
            "".join(f"{n}:{headers[n].strip()}\n" for n in names),
            ";".join(names),
            payload_sha256,
        ]
    )
    day = amz_date[:8]
    scope = f"{day}/{region}/{service}/aws4_request"
    to_sign = "\n".join(
        ["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()]
    )
    key = _hmac(
        _hmac(_hmac(_hmac(f"AWS4{secret_key}".encode(), day), region), service), "aws4_request"
    )
    signature = hmac.new(key, to_sign.encode(), hashlib.sha256).hexdigest()
    return (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, "
        f"SignedHeaders={';'.join(names)}, Signature={signature}"
    )
