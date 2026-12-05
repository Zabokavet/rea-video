"""Shared HTTP plumbing and error types for providers."""
from __future__ import annotations

import time
from typing import Any

import requests


class ProviderError(RuntimeError):
    """A provider call failed. `message` is safe to show to the user (never contains keys)."""

    def __init__(self, message: str, *, provider: str = "", status: int | None = None):
        super().__init__(message)
        self.provider = provider
        self.status = status


class NotConfigured(ProviderError):
    """The feature needs an API key that is not set on the server."""


def _detail(resp: requests.Response) -> str:
    try:
        data = resp.json()
    except ValueError:
        return (resp.text or "").strip()[:300]
    if isinstance(data, dict):
        for key in ("error", "detail", "message"):
            v = data.get(key)
            if isinstance(v, dict):
                return str(v.get("message") or v.get("msg") or v.get("status") or v)[:300]
            if isinstance(v, list) and v:
                return str(v[0].get("msg") if isinstance(v[0], dict) else v[0])[:300]
            if v:
                return str(v)[:300]
    return str(data)[:300]


_HINTS = {401: "the API key was rejected — check it on the server",
          402: "the account is out of credits or the plan does not allow this",
          403: "the account is not allowed to use this feature",
          413: "the file is too large for this service",
          429: "rate limited or quota exceeded — wait and retry"}


def request(provider: str, method: str, url: str, *, retries: int = 2, timeout: float = 180, **kw: Any) -> requests.Response:
    """HTTP call with retry on transient failures and a readable error on everything else."""
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = requests.request(method, url, timeout=timeout, **kw)
        except requests.RequestException as e:
            last = e
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                # rewind any file objects before retrying a multipart upload
                for f in (kw.get("files") or {}).values() if isinstance(kw.get("files"), dict) else []:
                    fh = f[1] if isinstance(f, tuple) else f
                    if hasattr(fh, "seek"):
                        fh.seek(0)
                continue
            raise ProviderError(f"{provider}: could not reach the service ({type(e).__name__}).", provider=provider) from e
        if resp.status_code in (500, 502, 503, 504) and attempt < retries:
            time.sleep(2.0 * (attempt + 1))
            continue
        if resp.status_code >= 400:
            hint = _HINTS.get(resp.status_code, "")
            msg = f"{provider} error {resp.status_code}: {_detail(resp)}"
            if hint:
                msg += f" ({hint})"
            raise ProviderError(msg, provider=provider, status=resp.status_code)
        return resp
    raise ProviderError(f"{provider}: request failed ({last}).", provider=provider)
