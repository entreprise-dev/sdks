from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import httpx


class EntrepriseError(Exception):
    """API or network failure. `status` is None when no response was received."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        status: int | None = None,
        request_id: str | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.request_id = request_id
        self.retry_after = retry_after


class AuthenticationError(EntrepriseError):
    """401: missing, invalid or revoked API key."""


class NotFoundError(EntrepriseError):
    """404: unknown, non-diffusible or opted-out company."""


class RateLimitError(EntrepriseError):
    """429: too many requests, or monthly quota used up (`code` is `quota_exceeded`)."""


_ERROR_BY_STATUS = {401: AuthenticationError, 404: NotFoundError, 429: RateLimitError}


def _parse_retry_after(header: str | None) -> float | None:
    if not header:
        return None
    if header.isdecimal():
        return float(header)
    try:
        date = parsedate_to_datetime(header)
    except ValueError:
        return None
    if date.tzinfo is None:
        date = date.replace(tzinfo=timezone.utc)
    return max(0.0, (date - datetime.now(timezone.utc)).total_seconds())


def _parse_body(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def error_from_response(response: httpx.Response, api_key: str) -> EntrepriseError:
    """A server or proxy may echo the key: it is masked in every field it controls."""
    body = _parse_body(response)
    # /v1 nests {error: {code, message, request_id}}; /v2 is flat {error, message, statusCode}.
    nested = body.get("error")
    source = nested if isinstance(nested, dict) else {**body, "code": nested}
    status = response.status_code

    def text(value: Any) -> str | None:
        return value.replace(api_key, "[redacted]") if isinstance(value, str) and value else None

    return _ERROR_BY_STATUS.get(status, EntrepriseError)(
        text(source.get("message")) or f"HTTP {status}",
        code=text(source.get("code")) or f"http_{status}",
        status=status,
        request_id=text(source.get("request_id")) or text(response.headers.get("x-request-id")),
        retry_after=_parse_retry_after(response.headers.get("retry-after")),
    )
