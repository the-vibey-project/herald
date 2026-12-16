"""Cloudflare R2 as a public media host: free tier, no egress fees, S3-compatible."""

import datetime
import hashlib

from herald.application.interfaces.clock_interface import ClockInterface
from herald.application.interfaces.media_host_interface import MediaHostInterface
from herald.infrastructure.requester import Requester
from herald.infrastructure.sigv4 import sign


class R2MediaHost(MediaHostInterface):
    """Uploads with a signed PUT and serves from the bucket's public URL."""

    def __init__(
        self,
        account_id: str,
        bucket: str,
        access_key: str,
        secret_key: str,
        public_url: str,
        requester: Requester,
        clock: ClockInterface,
    ) -> None:
        """Take the bucket's coordinates, its S3 API token pair and its public base URL."""
        self._host = f"{account_id}.r2.cloudflarestorage.com"
        self._bucket = bucket
        self._access_key = access_key
        self._secret_key = secret_key
        self._public_url = public_url.rstrip("/")
        self._requester = requester
        self._clock = clock

    def upload(self, key: str, data: bytes, content_type: str) -> str:
        """PUT the object (same key overwrites, so a retry is harmless) and return its URL."""
        self._send("PUT", key, data, {"Content-Type": content_type})
        return f"{self._public_url}/{key}"

    def remove(self, key: str) -> None:
        """DELETE the object; R2 answers 204 whether or not it was there."""
        self._send("DELETE", key, b"", {})

    def _send(self, method: str, key: str, data: bytes, extra: dict[str, str]) -> None:
        amz_date = datetime.datetime.fromtimestamp(self._clock.now(), datetime.UTC).strftime(
            "%Y%m%dT%H%M%SZ"
        )
        payload = hashlib.sha256(data).hexdigest()
        path = f"/{self._bucket}/{key}"
        signed = {"host": self._host, "x-amz-content-sha256": payload, "x-amz-date": amz_date}
        authorization = sign(
            method=method,
            path=path,
            headers=signed,
            payload_sha256=payload,
            amz_date=amz_date,
            region="auto",
            service="s3",
            access_key=self._access_key,
            secret_key=self._secret_key,
        )
        response = self._requester(
            method,
            f"https://{self._host}{path}",
            data=data,
            headers={
                "Authorization": authorization,
                **extra,
                "x-amz-content-sha256": payload,
                "x-amz-date": amz_date,
            },
            timeout=60.0,
        )
        response.raise_for_status()
