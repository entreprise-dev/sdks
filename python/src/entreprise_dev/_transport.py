import asyncio
import json
import math
import random
import re
import time
from collections.abc import AsyncGenerator, Generator, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Generic, Literal, TypeVar

import httpx

from .errors import EntrepriseError, error_from_response

T = TypeVar("T")

DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2
MAX_BACKOFF = 8.0
MAX_RETRY_AFTER = 30.0
GATEWAY_ERRORS = (502, 503, 504)
# `token` stays allowed: it is the short-lived signed token of a PDF download.
CREDENTIAL_PARAMS = {"api_token", "api_key", "api-key"}


def checked_key(api_key: str) -> str:
    # httpx quotes an invalid header value in its error, so a malformed key must never reach it.
    if not isinstance(api_key, str) or not re.fullmatch(r"[\x21-\x7e]+", api_key):
        raise ValueError("api_key must be a non-empty string of printable ASCII characters")
    return api_key


def checked_timeout(timeout: float) -> float:
    is_number = isinstance(timeout, (int, float)) and not isinstance(timeout, bool)
    if not is_number or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a finite positive number")
    return timeout


def _checked_retries(max_retries: int) -> int:
    if not isinstance(max_retries, int) or isinstance(max_retries, bool) or max_retries < 0:
        raise ValueError("max_retries must be a non-negative integer")
    return max_retries


@dataclass(frozen=True)
class Route(Generic[T]):
    """An API call whose decoded response (or row, for an export) is a `T`."""

    path: str
    query: Mapping[str, Any] | None = None
    method: Literal["GET", "POST", "DELETE"] = "GET"
    body: Any = None
    accept: str = "application/json"
    # False when a gateway error may hide a write or a charge that succeeded.
    idempotent: bool = True


def _query_value(value: Any) -> Any:
    is_list = isinstance(value, Sequence) and not isinstance(value, (str, bytes))
    return ",".join(map(str, value)) if is_list else value


def _build_request(client: httpx.Client | httpx.AsyncClient, route: Route[Any]) -> httpx.Request:
    if any(name.lower() in CREDENTIAL_PARAMS for name in route.query or {}):
        raise ValueError("Credentials are not accepted as query parameters: pass api_key to the client")
    query = {name: _query_value(value) for name, value in (route.query or {}).items() if value is not None}
    return client.build_request(
        route.method,
        route.path,
        params=query,
        json=route.body,
        headers={"accept": route.accept},
    )


def _retry_delay(error: EntrepriseError, attempt: int, max_retries: int, route: Route[Any]) -> float | None:
    retryable = error.status == 429 or (error.status in GATEWAY_ERRORS and route.idempotent)
    retry_after = error.retry_after or 0.0
    # A long Retry-After means an exhausted quota: surface it instead of blocking the caller.
    if not retryable or attempt >= max_retries or retry_after > MAX_RETRY_AFTER:
        return None
    return retry_after + random.uniform(0, min(MAX_BACKOFF, 0.5 * 2**attempt))


@contextmanager
def _network_errors() -> Iterator[None]:
    # An httpx error holds the request and its unmasked `api-key` header: neither cause nor context may keep it.
    try:
        try:
            yield
        except httpx.TimeoutException:
            raise EntrepriseError("The API did not respond in time", code="timeout") from None
        except httpx.RequestError as error:
            message = f"Network request failed ({type(error).__name__})"
            raise EntrepriseError(message, code="network_error") from None
    except EntrepriseError as failure:
        failure.__context__ = None
        raise


def _parse_json(content: bytes, status: int) -> Any:
    try:
        return json.loads(content)
    except ValueError:
        # The parser's error carries the body, which may hold a signing secret.
        raise EntrepriseError("Response is not valid JSON", code="invalid_response", status=status) from None


class _NdjsonDecoder:
    # httpx's iter_lines also splits on U+2028 and U+0085, which are legal inside JSON strings.
    def __init__(self, status: int) -> None:
        self._status = status
        self._pending = b""

    def feed(self, chunk: bytes) -> Iterator[Any]:
        *lines, self._pending = (self._pending + chunk).split(b"\n")
        for line in lines:
            if line.strip():
                yield _parse_json(line, self._status)


class _Truncation:
    """`truncated` is None until the first row is requested."""

    _headers: httpx.Headers

    @property
    def truncated(self) -> bool | None:
        """True when more companies match than the export delivers: `max_rows` or the monthly row quota was reached."""
        value = self._headers.get("x-entreprise-truncated")
        return None if value is None else value == "true"


class ExportStream(_Truncation, Generator[T, None, None]):
    """Rows of an export."""

    def __init__(self, rows: Generator[T, None, None], headers: httpx.Headers) -> None:
        self._rows = rows
        self._headers = headers

    def send(self, value: None, /) -> T:
        return self._rows.send(value)

    def throw(self, *error: Any) -> T:
        return self._rows.throw(*error)

    def close(self) -> None:
        self._rows.close()


class AsyncExportStream(_Truncation, AsyncGenerator[T, None]):
    """Rows of an export."""

    def __init__(self, rows: AsyncGenerator[T, None], headers: httpx.Headers) -> None:
        self._rows = rows
        self._headers = headers

    async def asend(self, value: None, /) -> T:
        return await self._rows.asend(value)

    async def athrow(self, *error: Any) -> T:
        return await self._rows.athrow(*error)

    async def aclose(self) -> None:
        await self._rows.aclose()


class SyncTransport:
    def __init__(self, client: httpx.Client, api_key: str, max_retries: int) -> None:
        self.client = client
        self._api_key = api_key
        self._max_retries = _checked_retries(max_retries)

    def content(self, route: Route[Any]) -> httpx.Response:
        response = self._open(route)
        try:
            with _network_errors():
                response.read()
        finally:
            response.close()
        return response

    def json(self, route: Route[T]) -> T:
        response = self.content(route)
        data: T = _parse_json(response.content, response.status_code)
        return data

    def ndjson(self, route: Route[T]) -> ExportStream[T]:
        headers = httpx.Headers()
        return ExportStream(self._rows(route, headers), headers)

    def _rows(self, route: Route[T], headers: httpx.Headers) -> Generator[T, None, None]:
        response = self._open(route)
        headers.update(response.headers)
        decoder = _NdjsonDecoder(response.status_code)
        try:
            with _network_errors():
                for chunk in response.iter_bytes():
                    yield from decoder.feed(chunk)
            yield from decoder.feed(b"\n")
        finally:
            response.close()

    def _open(self, route: Route[Any]) -> httpx.Response:
        attempt = 0
        while True:
            with _network_errors():
                response = self.client.send(_build_request(self.client, route), stream=True)
                if response.is_success:
                    return response
                try:
                    response.read()
                finally:
                    response.close()
            error = error_from_response(response, self._api_key)
            delay = _retry_delay(error, attempt, self._max_retries, route)
            if delay is None:
                raise error
            time.sleep(delay)
            attempt += 1


class AsyncTransport:
    def __init__(self, client: httpx.AsyncClient, api_key: str, max_retries: int) -> None:
        self.client = client
        self._api_key = api_key
        self._max_retries = _checked_retries(max_retries)

    async def content(self, route: Route[Any]) -> httpx.Response:
        response = await self._open(route)
        try:
            with _network_errors():
                await response.aread()
        finally:
            await response.aclose()
        return response

    async def json(self, route: Route[T]) -> T:
        response = await self.content(route)
        data: T = _parse_json(response.content, response.status_code)
        return data

    def ndjson(self, route: Route[T]) -> AsyncExportStream[T]:
        headers = httpx.Headers()
        return AsyncExportStream(self._rows(route, headers), headers)

    async def _rows(self, route: Route[T], headers: httpx.Headers) -> AsyncGenerator[T, None]:
        response = await self._open(route)
        headers.update(response.headers)
        decoder = _NdjsonDecoder(response.status_code)
        try:
            with _network_errors():
                async for chunk in response.aiter_bytes():
                    for row in decoder.feed(chunk):
                        yield row
            for row in decoder.feed(b"\n"):
                yield row
        finally:
            await response.aclose()

    async def _open(self, route: Route[Any]) -> httpx.Response:
        attempt = 0
        while True:
            with _network_errors():
                response = await self.client.send(_build_request(self.client, route), stream=True)
                if response.is_success:
                    return response
                try:
                    await response.aread()
                finally:
                    await response.aclose()
            error = error_from_response(response, self._api_key)
            delay = _retry_delay(error, attempt, self._max_retries, route)
            if delay is None:
                raise error
            await asyncio.sleep(delay)
            attempt += 1
