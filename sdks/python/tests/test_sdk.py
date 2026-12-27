import asyncio
import json
import socket
import traceback
from collections import UserList
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Generator, Iterator
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from typing import Any, Literal, get_args

import httpx
import pytest
from typing_extensions import assert_type, get_type_hints

import entreprise_dev
from entreprise_dev import (
    AsyncEntrepriseClient,
    AsyncPappersClient,
    AuthenticationError,
    BodaccNotice,
    CompanyCompliance,
    CompanyContracts,
    CompanyGroup,
    CompanyHistory,
    CompanyIp,
    CompanyProperties,
    CourtDecisionsMeta,
    CourtDecisionsResponse,
    CourtDecisionsSource,
    DirectorSanctionHit,
    EntrepriseClient,
    EntrepriseError,
    EstablishmentsResponse,
    LocalDataMeta,
    LocalDataResponse,
    LocalDataSource,
    NotFoundError,
    PappersClient,
    RateLimitError,
    types,
    verify_webhook_signature,
)
from entreprise_dev.types import (
    AdministrativeDecision,
    AlertEventType,
    BlacklistEntry,
    CollectiveAgreement,
    CompanySignals,
    ContractParty,
    CourtDecisionsPage,
    DpoOrganisation,
    EstablishmentSuccession,
    GroupEntity,
    GroupException,
    HealthEntity,
    HealthFacility,
    IntellectualProperty,
    LinkedEstablishment,
    PappersDirigeant,
    PappersPage,
    PappersPublication,
    PappersPublicationCompany,
    PropertyParcel,
    PropertyPremises,
    PublicContract,
    TitleHolder,
    WebhookEvent,
)

SIREN = "780129987"
SIRET = "78012998703591"
ALERT = {
    "name": "Insolvencies in Paris",
    "event_types": ["procedure_collective"],
    "departements": ["75"],
    "channel_type": "email",
    "email_to": "user@example.test",
}
OK: dict[str, Any] = {"data": {}, "meta": {}}


def test_event_types_match_the_api() -> None:
    assert get_args(AlertEventType) == (
        "creation",
        "procedure_collective",
        "cession_fonds",
        "director_changed",
        "status_changed",
        "capital_changed",
        "depot_comptes",
        "registry_changed",
    )
    assert get_args(WebhookEvent) == (
        "company.ceased",
        "company.collective_procedure",
        "company.business_sale",
        "company.accounts_deposited",
        "company.registry_changed",
        "company.notice_corrected",
        "company.notice_cancelled",
        "company.director_changed",
        "company.financials_filed",
        "company.document_filed",
        "company.capital_changed",
        "company.sanction_hit",
        "alert.matched",
        "*",
    )


class Server:
    """Replays replies in order, repeating the last one."""

    def __init__(self, *replies: Any) -> None:
        self.replies = replies
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        reply = self.replies[min(len(self.requests), len(self.replies)) - 1]
        if isinstance(reply, Exception):
            raise reply
        response: httpx.Response = reply()
        return response


def reply(status: int = 200, body: Any = OK, **headers: Any) -> Callable[[], httpx.Response]:
    headers = {name.replace("_", "-"): value for name, value in headers.items()}
    return lambda: httpx.Response(status, json=body, headers=headers)


def v1_error(status: int, code: str, **headers: Any) -> Callable[[], httpx.Response]:
    return reply(status, {"error": {"code": code, "message": f"m:{code}", "request_id": "req_1"}}, **headers)


class Chunks(httpx.SyncByteStream, httpx.AsyncByteStream):
    def __init__(self, chunks: Any, error: Any = None) -> None:
        self.chunks, self.error, self.closed = chunks, error, False

    def __iter__(self) -> Iterator[bytes]:
        yield from self.chunks
        if self.error:
            raise self.error

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for chunk in self:
            yield chunk

    def close(self) -> None:
        self.closed = True

    async def aclose(self) -> None:
        self.closed = True


def runner(mode: str, client_class: Any, async_client_class: Any) -> Callable[..., Any]:
    """Runs one method on a fresh client; exports are drained to a list."""

    async def run_async(server: Any, method: str, *args: Any, options: Any = None, **kwargs: Any) -> Any:
        transport = httpx.MockTransport(server)
        async with async_client_class("ent_test", transport=transport, **(options or {})) as client:
            result = getattr(client, method)(*args, **kwargs)
            return [row async for row in result] if isinstance(result, AsyncGenerator) else await result

    def run_sync(server: Any, method: str, *args: Any, options: Any = None, **kwargs: Any) -> Any:
        with client_class("ent_test", transport=httpx.MockTransport(server), **(options or {})) as client:
            result = getattr(client, method)(*args, **kwargs)
            return list(result) if isinstance(result, Generator) else result

    return run_sync if mode == "sync" else lambda *args, **kwargs: asyncio.run(run_async(*args, **kwargs))


@pytest.fixture(params=["sync", "async"])
def mode(request: pytest.FixtureRequest) -> Any:
    return request.param


@pytest.fixture
def call(mode: str) -> Callable[..., Any]:
    return runner(mode, EntrepriseClient, AsyncEntrepriseClient)


@pytest.fixture
def call_v2(mode: str) -> Callable[..., Any]:
    return runner(mode, PappersClient, AsyncPappersClient)


@pytest.fixture(autouse=True)
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    delays = []

    async def async_sleep(delay: float) -> None:
        delays.append(delay)

    monkeypatch.setattr("entreprise_dev._transport.time.sleep", delays.append)
    monkeypatch.setattr("entreprise_dev._transport.asyncio.sleep", async_sleep)
    return delays


@pytest.mark.parametrize(
    ("method", "args", "kwargs", "expected", "body"),
    [
        ("get_company", [SIREN], {}, f"GET /v1/companies/{SIREN}", None),
        ("get_company", [SIREN], {"live": True}, f"GET /v1/companies/{SIREN}?live=true", None),
        ("get_establishment", [SIRET], {}, f"GET /v1/establishments/{SIRET}", None),
        ("search", [], {"q": "a&b"}, "GET /v1/search?q=a%26b", None),
        (
            "search",
            [],
            {"naf": ["62.01Z", "62.02A"], "ess": False, "facets": True, "cursor": "a+b="},
            "GET /v1/search?naf=62.01Z%2C62.02A&ess=false&facets=true&cursor=a%2Bb%3D",
            None,
        ),
        ("batch_companies", [[SIREN]], {}, "POST /v1/companies/batch", {"sirens": [SIREN]}),
        ("get_directors", [SIREN], {}, f"GET /v1/companies/{SIREN}/directors", None),
        ("get_financials", [SIREN], {}, f"GET /v1/companies/{SIREN}/financials", None),
        ("establishments", [SIREN], {}, f"GET /v1/companies/{SIREN}/establishments?page=1&per_page=20", None),
        (
            "establishments",
            [SIREN],
            {"page": 2, "per_page": 50},
            f"GET /v1/companies/{SIREN}/establishments?page=2&per_page=50",
            None,
        ),
        ("get_company_annual_accounts", [SIREN], {}, f"GET /v1/companies/{SIREN}/accounts", None),
        ("get_association", [" w2a1234567 "], {}, "GET /v1/associations/W2A1234567", None),
        (
            "search_associations",
            ["a&b"],
            {},
            "GET /v1/associations/search?q=a%26b&active_only=true&page=1&per_page=20",
            None,
        ),
        (
            "search_associations",
            ["judo"],
            {"departement": "75", "active_only": False, "page": 2, "per_page": 50},
            "GET /v1/associations/search?q=judo&departement=75&active_only=false&page=2&per_page=50",
            None,
        ),
        ("get_bodacc", [SIREN], {}, f"GET /v1/companies/{SIREN}/bodacc", None),
        (
            "get_bodacc",
            [SIREN],
            {
                "limit": 500,
                "cursor": "2026-11-10|A1",
                "famille": "dpc",
                "date_min": "2020-01-01",
                "date_max": "2026-12-31",
            },
            (
                f"GET /v1/companies/{SIREN}/bodacc"
                "?limit=500&cursor=2026-11-10%7CA1&famille=dpc&date_min=2020-01-01&date_max=2026-12-31"
            ),
            None,
        ),
        ("get_company_signals", [SIREN], {}, f"GET /v1/companies/{SIREN}/signals", None),
        ("get_company_signals", [SIREN], {"live": False}, f"GET /v1/companies/{SIREN}/signals?live=false", None),
        (
            "get_court_decisions",
            [SIREN],
            {},
            f"GET /v1/companies/{SIREN}/court-decisions?page=0&page_size=10",
            None,
        ),
        (
            "get_court_decisions",
            [SIREN],
            {"page": 2, "page_size": 50},
            f"GET /v1/companies/{SIREN}/court-decisions?page=2&page_size=50",
            None,
        ),
        ("get_properties", [SIREN], {}, f"GET /v1/companies/{SIREN}/properties?page=1&per_page=20", None),
        ("get_contracts", [SIREN], {}, f"GET /v1/companies/{SIREN}/contracts?page=1&per_page=20", None),
        ("get_history", [SIREN], {}, f"GET /v1/companies/{SIREN}/history?page=1&per_page=20", None),
        ("get_group", [SIREN], {}, f"GET /v1/companies/{SIREN}/group?page=1&per_page=20", None),
        ("get_compliance", [SIREN], {}, f"GET /v1/companies/{SIREN}/compliance?page=1&per_page=20", None),
        ("get_ip", [SIREN], {}, f"GET /v1/companies/{SIREN}/ip?page=1&per_page=20", None),
        ("get_documents", [SIREN], {}, f"GET /v1/companies/{SIREN}/documents", None),
        ("list_webhooks", [], {}, "GET /v1/webhooks", None),
        ("delete_webhook", ["../api-keys/1"], {}, "DELETE /v1/webhooks/..%2Fapi-keys%2F1", None),
        ("list_watches", [], {}, "GET /v1/watches", None),
        (
            "create_watch",
            [SIREN],
            {"webhook_id": "1"},
            "POST /v1/watches",
            {"siren": SIREN, "webhook_id": "1"},
        ),
        (
            "create_watch",
            [SIREN],
            {"email_to": "user@example.test"},
            "POST /v1/watches",
            {"siren": SIREN, "email_to": "user@example.test"},
        ),
        (
            "watch_companies_bulk",
            [[SIREN]],
            {"webhook_id": "1", "email_to": "user@example.test"},
            "POST /v1/watches/bulk",
            {"sirens": [SIREN], "webhook_id": "1", "email_to": "user@example.test"},
        ),
        ("list_alerts", [], {}, "GET /v1/alerts", None),
        ("create_alert", [], ALERT, "POST /v1/alerts", ALERT),
        ("delete_alert", ["../webhooks/1"], {}, "DELETE /v1/alerts/..%2Fwebhooks%2F1", None),
        ("list_alert_deliveries", ["alr_1"], {}, "GET /v1/alerts/alr_1/deliveries", None),
        ("delete_watch", [SIREN], {}, f"DELETE /v1/watches/{SIREN}", None),
        (
            "create_webhook",
            ["https://a.test"],
            {"event_types": ["company.ceased"]},
            "POST /v1/webhooks",
            {"url": "https://a.test", "event_types": ["company.ceased"]},
        ),
        ("account_usage", [], {}, "GET /v1/account/usage", None),
    ],
)
def test_v1_routes(call: Any, method: str, args: Any, kwargs: Any, expected: Any, body: Any) -> None:
    server = Server(reply())
    assert call(server, method, *args, **kwargs) == OK
    [request] = server.requests
    assert f"{request.method} {request.url.raw_path.decode()}" == expected
    assert request.url.host == "api.entreprise.dev"
    assert request.headers["authorization"] == "Bearer ent_test"
    assert (json.loads(request.content) if request.content else None) == body


@pytest.mark.parametrize(
    ("method", "argument"),
    [
        ("get_company", "../webhooks"),
        ("get_establishment", SIREN),
        ("batch_companies", [SIREN, "1"]),
        ("create_watch", "1"),
        ("delete_watch", "1"),
        ("watch_companies_bulk", [SIREN, "1"]),
        ("get_company_signals", "1"),
        ("establishments", "1"),
        ("get_company_annual_accounts", "1"),
        ("get_association", SIREN),
        ("get_association", "W12345678"),
        ("get_association", "W75123456X"),
        ("get_association", "../webhooks"),
        ("get_court_decisions", "1"),
        ("get_properties", "1"),
        ("get_contracts", "1"),
        ("get_history", "1"),
        ("get_group", "1"),
        ("get_compliance", "1"),
        ("get_ip", "1"),
        ("download_fiche_pdf", "1"),
        ("download_avis_sirene_pdf", "1"),
    ],
)
def test_malformed_identifiers_never_reach_the_network(call: Any, method: str, argument: Any) -> None:
    server = Server(reply())
    with pytest.raises(ValueError):
        call(server, method, argument)
    assert server.requests == []


@pytest.mark.parametrize(
    ("status", "error_type"),
    [(401, AuthenticationError), (403, EntrepriseError), (404, NotFoundError), (500, EntrepriseError)],
)
def test_errors_are_typed_and_not_retried(call: Any, status: int, error_type: Any) -> None:
    server = Server(v1_error(status, "some_code"))
    with pytest.raises(EntrepriseError) as caught:
        call(server, "get_company", SIREN)
    error = caught.value
    assert type(error) is error_type
    assert (error.status, error.code, str(error), error.request_id) == (status, "some_code", "m:some_code", "req_1")
    assert len(server.requests) == 1


def test_non_json_error_keeps_status_and_header_request_id(call: Any) -> None:
    server = Server(lambda: httpx.Response(502, text="<html>", headers={"x-request-id": "req_h"}))
    with pytest.raises(EntrepriseError) as caught:
        call(server, "account_usage", options={"max_retries": 0})
    assert (caught.value.status, caught.value.code, caught.value.request_id) == (502, "http_502", "req_h")


@pytest.mark.parametrize("status", [429, 502, 503, 504])
def test_retry_waits_for_retry_after_with_jitter(call: Any, sleeps: list[float], status: int) -> None:
    server = Server(v1_error(status, "busy", retry_after="2"), reply())
    assert call(server, "account_usage") == OK
    assert len(server.requests) == 2
    assert 2 <= sleeps[0] <= 2.5


def test_retries_are_bounded(call: Any, sleeps: list[float]) -> None:
    server = Server(v1_error(429, "rate_limited"))
    with pytest.raises(RateLimitError):
        call(server, "account_usage", options={"max_retries": 3})
    assert len(server.requests) == 4
    assert all(delay <= limit for delay, limit in zip(sleeps, [0.5, 1, 2], strict=True))


@pytest.mark.parametrize("as_date", [False, True])
def test_long_retry_after_is_raised_immediately(call: Any, as_date: Any) -> None:
    in_one_hour = datetime.now(timezone.utc) + timedelta(hours=1)
    header = format_datetime(in_one_hour, usegmt=True) if as_date else "3600"
    server = Server(v1_error(429, "quota_exceeded", retry_after=header))
    with pytest.raises(RateLimitError) as caught:
        call(server, "account_usage")
    assert caught.value.retry_after == pytest.approx(3600, abs=5)
    assert len(server.requests) == 1


unsafe_calls = pytest.mark.parametrize(
    ("method", "args", "kwargs"),
    [
        ("get_company", [SIREN], {}),
        ("search", [], {"q": "renault"}),
        ("create_webhook", ["https://a.test"], {}),
        ("batch_companies", [[SIREN]], {}),
        ("create_watch", [SIREN], {}),
        ("watch_companies_bulk", [[SIREN]], {}),
        ("create_alert", [], ALERT),
        ("delete_webhook", ["1"], {}),
        ("delete_watch", [SIREN], {}),
        ("delete_alert", ["1"], {}),
        ("establishments", [SIREN], {}),
        ("get_company_annual_accounts", [SIREN], {}),
        ("get_association", ["W751234567"], {}),
        ("search_associations", ["judo"], {}),
    ],
)


@unsafe_calls
@pytest.mark.parametrize("status", [502, 503, 504])
def test_unsafe_calls_are_not_replayed_on_gateway_errors(
    call: Any, status: int, method: str, args: Any, kwargs: Any
) -> None:
    server = Server(v1_error(status, "unavailable"), reply())
    with pytest.raises(EntrepriseError) as caught:
        call(server, method, *args, **kwargs)
    assert caught.value.status == status
    assert len(server.requests) == 1


@unsafe_calls
def test_unsafe_calls_are_replayed_on_429_which_is_refused_before_any_write_or_charge(
    call: Any, method: str, args: Any, kwargs: Any
) -> None:
    server = Server(v1_error(429, "rate_limit_exceeded", retry_after="0"), reply())
    assert call(server, method, *args, **kwargs) == OK
    assert len(server.requests) == 2


@pytest.mark.parametrize("name", ["api_token", "api_key", "api-key", "API_Token", "Api_Key"])
def test_credentials_in_query_parameters_are_refused_without_being_quoted(call: Any, call_v2: Any, name: str) -> None:
    server = Server(reply())
    for run, method in [
        (call_v2, "entreprise"),
        (call_v2, "recherche"),
        (call, "search"),
        (call, "iter_prospection_export"),
    ]:
        with pytest.raises(ValueError) as caught:
            run(server, method, **{name: "do_not_leak"})
        assert "do_not_leak" not in str(caught.value)
    assert server.requests == []


@pytest.mark.parametrize("client_class", [EntrepriseClient, AsyncEntrepriseClient, PappersClient, AsyncPappersClient])
def test_invalid_timeouts_and_retry_counts_are_refused(client_class: Any) -> None:
    invalid = {
        "timeout": [float("inf"), float("nan"), -1, 0, True, None, "10"],
        "max_retries": [float("inf"), float("nan"), -1, 1.5, True, None, "2"],
    }
    for option, values in invalid.items():
        for value in values:
            with pytest.raises(ValueError, match=option):
                client_class("ent_test", **{option: value})
    client_class("ent_test", timeout=1.5, max_retries=0)


@pytest.mark.parametrize("client_class", [EntrepriseClient, AsyncEntrepriseClient, PappersClient, AsyncPappersClient])
@pytest.mark.parametrize("api_key", ["", "ent_test\n", "ent_tést", None])
def test_malformed_api_key_is_refused_without_being_quoted(client_class: Any, api_key: str) -> None:
    with pytest.raises(ValueError) as caught:
        client_class(api_key)
    assert "ent_t" not in str(caught.value)


@pytest.mark.parametrize("failure", [v1_error(401, "unauthorized"), httpx.ConnectError("down")])
def test_api_key_never_appears_in_repr_or_errors(failure: Any) -> None:
    api_key = "ent_test_do_not_leak"
    with EntrepriseClient(api_key, transport=httpx.MockTransport(Server(failure))) as client:
        with pytest.raises(EntrepriseError) as caught:
            client.account_usage()
        assert api_key not in repr(client) + repr(caught.value) + repr(vars(caught.value))
    assert api_key not in "".join(traceback.format_exception(caught.value))


def test_reflected_key_is_masked_in_every_error_field(call: Any, call_v2: Any) -> None:
    text, masked = "key ent_test and ent_test", "key [redacted] and [redacted]"
    for run, method, body, headers in [
        (call, "account_usage", {"error": {"code": text, "message": text, "request_id": text}}, {}),
        (call_v2, "suivi_jetons", {"statusCode": 401, "error": text, "message": text}, {"x_request_id": text}),
    ]:
        with pytest.raises(AuthenticationError) as caught:
            run(Server(reply(401, body, **headers)), method)
        error = caught.value
        assert (str(error), error.code, error.request_id) == (masked, masked, masked)


def test_error_fields_that_are_not_text_are_ignored(call: Any) -> None:
    body = {"error": {"code": ["ent_test"], "message": {"key": "ent_test"}, "request_id": ["ent_test"]}}
    with pytest.raises(EntrepriseError) as caught:
        call(Server(reply(500, body)), "account_usage")
    assert (str(caught.value), caught.value.code, caught.value.request_id) == ("HTTP 500", "http_500", None)


@pytest.mark.parametrize("raised", [httpx.ReadTimeout("slow"), httpx.ConnectError("down")])
def test_network_errors_do_not_keep_the_request_and_its_key(call: Any, call_v2: Any, raised: Any) -> None:
    cut = Server(lambda: httpx.Response(200, stream=Chunks([], raised)))
    for run, server, method in [
        (call, Server(raised), "account_usage"),
        (call_v2, Server(raised), "suivi_jetons"),
        (call, cut, "account_usage"),
        (call, cut, "iter_prospection_export"),
    ]:
        with pytest.raises(EntrepriseError) as caught:
            run(server, method)
        assert caught.value.__cause__ is None
        assert caught.value.__context__ is None


def test_every_public_type_is_exported() -> None:
    public = {name for name, value in vars(types).items() if getattr(value, "__module__", "") == types.__name__}
    aliases = {name for name, value in vars(types).items() if get_args(value)}
    assert (public | aliases) - {"T"} <= set(entreprise_dev.__all__)


def test_stalled_server_times_out(mode: str) -> None:
    with socket.create_server(("127.0.0.1", 0)) as listener:
        options: dict[str, Any] = {
            "base_url": f"http://127.0.0.1:{listener.getsockname()[1]}/v1",
            "timeout": 0.05,
            "transport": None,
        }

        async def run_async() -> Any:
            async with AsyncEntrepriseClient("ent_test", **options) as client:
                await client.account_usage()

        with pytest.raises(EntrepriseError) as caught:
            if mode == "async":
                asyncio.run(run_async())
            else:
                EntrepriseClient("ent_test", **options).account_usage()
    assert caught.value.code == "timeout"


@pytest.mark.parametrize(
    ("raised", "code"), [(httpx.ReadTimeout("slow"), "timeout"), (httpx.ConnectError("down"), "network_error")]
)
def test_network_failures_are_typed(call: Any, raised: Any, code: str) -> None:
    with pytest.raises(EntrepriseError) as caught:
        call(Server(raised), "account_usage")
    assert (caught.value.status, caught.value.code) == (None, code)


def test_invalid_json_success_is_typed(call: Any) -> None:
    with pytest.raises(EntrepriseError) as caught:
        call(Server(lambda: httpx.Response(200, text='{"signing_secret": "abc')), "account_usage")
    assert caught.value.code == "invalid_response"
    assert caught.value.__cause__ is None


def test_export_decodes_rows_across_arbitrary_chunks(call: Any) -> None:
    payload = '{"siren":"1","name":"Été\u2028"}\n\n{"siren":"2"}\r\n{"siren":"3"}'.encode()
    stream = Chunks([bytes([byte]) for byte in payload])
    server = Server(lambda: httpx.Response(200, stream=stream))
    rows = call(server, "iter_prospection_export", departments=["75"])
    assert rows == [{"siren": "1", "name": "Été\u2028"}, {"siren": "2"}, {"siren": "3"}]
    assert server.requests[0].url.raw_path == b"/v1/prospection/export?departments=75&format=ndjson"
    assert stream.closed


def test_outreach_export_asks_for_the_cnil_format(call: Any) -> None:
    server = Server(lambda: httpx.Response(200, content=b'{"siren":"1","company_name":"ACME"}\n'))
    assert call(server, "iter_outreach_export", departments=["75"], max_rows=5) == [
        {"siren": "1", "company_name": "ACME"}
    ]
    assert server.requests[0].url.raw_path == b"/v1/prospection/export?departments=75&max_rows=5&format=outreach_jsonl"


@pytest.mark.parametrize(
    ("stream", "code"),
    [
        (Chunks([b'{"siren":"1"}\n'], httpx.RemoteProtocolError("cut")), "network_error"),
        (Chunks([b'{"siren":\n']), "invalid_response"),
    ],
)
def test_broken_export_raises(call: Any, stream: Any, code: str) -> None:
    with pytest.raises(EntrepriseError) as caught:
        call(Server(lambda: httpx.Response(200, stream=stream)), "iter_prospection_export")
    assert caught.value.code == code
    assert stream.closed


def test_export_retries_429_then_maps_api_errors_and_never_replays_503(call: Any) -> None:
    server = Server(v1_error(429, "rate_limited", retry_after="0"), v1_error(401, "unauthorized"))
    with pytest.raises(AuthenticationError):
        call(server, "iter_prospection_export")
    assert len(server.requests) == 2

    gateway = Server(v1_error(503, "unavailable"), reply())
    with pytest.raises(EntrepriseError) as caught:
        call(gateway, "iter_prospection_export")
    assert caught.value.status == 503
    assert len(gateway.requests) == 1


@pytest.mark.parametrize(("header", "expected"), [("true", True), ("false", False), (None, None)])
def test_exports_expose_the_truncation_header(mode: str, header: str | None, expected: bool | None) -> None:
    headers = {"x-entreprise-truncated": header} if header else {}
    server = Server(lambda: httpx.Response(200, content=b'{"siren":"1"}\n', headers=headers))
    transport = httpx.MockTransport(server)

    async def run_async() -> None:
        async with AsyncEntrepriseClient("ent_test", transport=transport) as client:
            rows = client.iter_prospection_export()
            assert rows.truncated is None
            assert [row["siren"] async for row in rows] == ["1"]
            assert rows.truncated is expected

    if mode == "async":
        return asyncio.run(run_async())
    with EntrepriseClient("ent_test", transport=transport) as client:
        rows = client.iter_prospection_export()
        assert rows.truncated is None
        assert [row["siren"] for row in rows] == ["1"]
        assert rows.truncated is expected


def test_async_export_closes_early() -> None:
    stream = Chunks([b'{"siren":"1"}\n'], AssertionError("read too far"))
    server = Server(lambda: httpx.Response(200, stream=stream))

    async def run() -> None:
        async with AsyncEntrepriseClient("ent_test", transport=httpx.MockTransport(server)) as client:
            rows = client.iter_prospection_export()
            assert (await rows.__anext__())["siren"] == "1"
            await rows.aclose()
            assert stream.closed

    asyncio.run(run())


@pytest.mark.parametrize("naf", [["62.01Z", "62.02A"], ("62.01Z", "62.02A"), UserList(["62.01Z", "62.02A"])])
def test_any_sequence_is_a_list_filter(call: Any, naf: Any) -> None:
    server = Server(reply())
    call(server, "search", q="ab", naf=naf)
    assert server.requests[0].url.query == b"q=ab&naf=62.01Z%2C62.02A"


# Expected value from `printf '1700000000.{"a":1}' | openssl dgst -sha256 -hmac whsec_test`, as in the API tests.
SIGNED_AT, SIGNED_BODY, DIGEST = (
    1_700_000_000,
    b'{"a":1}',
    "38877139021993b830af32feea6e18a8da83eb2f6e49ee50bd9e4cf4ca4d3789",
)
SIGNATURE = f"t={SIGNED_AT},v1={DIGEST}"


@pytest.mark.parametrize(
    ("body", "header", "secret", "expected"),
    [
        (SIGNED_BODY, SIGNATURE, "whsec_test", True),
        (SIGNED_BODY.decode(), SIGNATURE, "whsec_test", True),
        (SIGNED_BODY + b" ", SIGNATURE, "whsec_test", False),
        (SIGNED_BODY, SIGNATURE, "whsec_other", False),
        (SIGNED_BODY, f"t={SIGNED_AT + 1},v1={DIGEST}", "whsec_test", False),
        *[
            (SIGNED_BODY, header, "whsec_test", False)
            for header in [
                None,
                "",
                DIGEST,
                f"v1={DIGEST}",
                f"t=x,v1={DIGEST}",
                f"t={SIGNED_AT},v1=abc",
                f"{SIGNATURE},v0=x",
                f"{SIGNATURE}\n",
                f"t={'9' * 5000},v1={DIGEST}",
            ]
        ],
    ],
)
def test_webhook_signature(
    monkeypatch: pytest.MonkeyPatch, body: bytes | str, header: str | None, secret: str, expected: bool
) -> None:
    monkeypatch.setattr("entreprise_dev.webhooks.time.time", lambda: SIGNED_AT)
    assert verify_webhook_signature(body, header, secret) is expected


@pytest.mark.parametrize(
    ("offset", "options", "expected"),
    [
        (300, {}, True),
        (301, {}, False),
        (-300, {}, True),
        (-301, {}, False),
        (301, {"tolerance_seconds": 600}, True),
        (11, {"tolerance_seconds": 10}, False),
        (0, {"tolerance_seconds": float("nan")}, False),
        (0, {"tolerance_seconds": float("inf")}, False),
        (0, {"tolerance_seconds": float("-inf")}, False),
        (0, {"tolerance_seconds": -1}, False),
    ],
)
def test_webhook_timestamp_tolerance(
    monkeypatch: pytest.MonkeyPatch, offset: int, options: dict[str, float], expected: bool
) -> None:
    monkeypatch.setattr("entreprise_dev.webhooks.time.time", lambda: SIGNED_AT + offset)
    assert verify_webhook_signature(SIGNED_BODY, SIGNATURE, "whsec_test", **options) is expected


def test_webhook_empty_secret_is_refused() -> None:
    with pytest.raises(ValueError):
        verify_webhook_signature(SIGNED_BODY, SIGNATURE, "")


def test_establishments_and_ip_coverage_are_typed() -> None:
    page: EstablishmentsResponse = {
        "data": {"siren": SIREN, "total": 226, "etablissements": [{"siret": SIRET, "siege": True}]},
        "meta": {"source": "sirene_local", "page": 1, "per_page": 1},
    }
    ip: CompanyIp = {
        **IP,
        "coverage": {"marques": "loaded", "brevets": "partial", "dessins": "unavailable"},
        "as_of": {"marques": "2026-12-01", "brevets": "2026-12-01", "dessins": None},
    }
    server = Server(reply(200, page), reply(200, {"data": ip, "meta": {}}))
    with EntrepriseClient("ent_test", transport=httpx.MockTransport(server)) as client:
        assert assert_type(client.establishments(SIREN, per_page=1), EstablishmentsResponse) == page
        assert client.get_ip(SIREN)["data"] == ip


def test_export_is_lazy_and_closes_early() -> None:
    stream = Chunks([b'{"siren":"1"}\n'], AssertionError("read too far"))
    server = Server(lambda: httpx.Response(200, stream=stream))
    with EntrepriseClient("ent_test", transport=httpx.MockTransport(server)) as client:
        rows = client.iter_prospection_export()
        first: Any = next(rows)
        assert first == {"siren": "1"}
        rows.close()
    assert stream.closed


def test_pappers_host_auth_and_siret(call_v2: Any) -> None:
    company = {"siren": SIREN, "etablissement": {"siret": SIRET}, "finances": None}
    server = Server(reply(206, company))
    assert call_v2(server, "entreprise", siren="552081317", siret=SIRET) == company
    [request] = server.requests
    assert str(request.url) == f"https://compat.entreprise.dev/v2/entreprise?siren=552081317&siret={SIRET}"
    assert request.headers["api-key"] == "ent_test"
    assert "authorization" not in request.headers


def test_pappers_recherche_cursor_and_type_drift(call_v2: Any) -> None:
    results = [{"siren": SIREN, "entreprise_cessee": 0}]
    first, last = {"resultats": results, "total": 2, "curseurSuivant": "c+2="}, {"resultats": results, "total": 2}
    server = Server(reply(200, first), reply(200, last))
    page = call_v2(server, "recherche", q="renault", curseur="*", par_curseur=1)
    assert page["resultats"][0]["entreprise_cessee"] == 0
    assert call_v2(server, "recherche", q="renault", curseur=page["curseurSuivant"], par_curseur=1) == last
    assert server.requests[1].url.params["curseur"] == "c+2="


PDF = b"%PDF\xff\x00"


def pdf_reply() -> httpx.Response:
    return httpx.Response(200, content=PDF, headers={"content-type": "application/pdf"})


def test_pappers_suggestions_and_jetons(call_v2: Any) -> None:
    suggestions = {"resultats_nom_entreprise": [{"siren": SIREN}]}
    jetons = {"jetons_abonnement": 10, "jetons_abonnement_utilises": 2, "jetons_pay_as_you_go_restants": 0}
    server = Server(reply(200, suggestions), reply(200, jetons))
    assert call_v2(server, "suggestions", "renault", longueur=5) == suggestions
    assert call_v2(server, "suivi_jetons") == jetons
    assert [request.url.raw_path.decode() for request in server.requests] == [
        "/v2/suggestions?q=renault&longueur=5",
        "/v2/suivi-jetons",
    ]


@pytest.mark.parametrize(
    ("method", "argument", "options", "expected"),
    [
        ("document_statuts", SIREN, {}, f"statuts?siren={SIREN}"),
        ("document_comptes_annuels", SIREN, {}, f"comptes-annuels?siren={SIREN}"),
        ("document_comptes_annuels", SIREN, {"annee": 2024}, f"comptes-annuels?siren={SIREN}&annee=2024"),
        ("document_telechargement", "a.b+c", {}, "telechargement?token=a.b%2Bc"),
        ("extrait_pappers", SIREN, {}, f"extrait_pappers?siren={SIREN}"),
        ("extrait_inpi", SIREN, {}, f"extrait_inpi?siren={SIREN}"),
        ("avis_situation_insee", SIREN, {}, f"avis_situation_insee?siren={SIREN}"),
        ("document_statuts", None, {"siret": SIRET, "annee": 2024}, f"statuts?siret={SIRET}&annee=2024"),
        ("document_comptes_annuels", None, {"siret": SIRET}, f"comptes-annuels?siret={SIRET}"),
        ("extrait_pappers", None, {"siret": SIRET}, f"extrait_pappers?siret={SIRET}"),
        ("extrait_inpi", None, {"siret": SIRET}, f"extrait_inpi?siret={SIRET}"),
    ],
)
def test_pappers_pdfs(call_v2: Any, method: str, argument: Any, options: Any, expected: Any) -> None:
    server = Server(pdf_reply, reply(404, {"statusCode": 404, "error": "Not Found", "message": "Introuvable"}))
    assert call_v2(server, method, argument, **options) == PDF
    assert server.requests[0].url.raw_path.decode() == f"/v2/document/{expected}"
    assert server.requests[0].headers["accept"] == "application/pdf"
    with pytest.raises(NotFoundError, match="Introuvable"):
        call_v2(server, method, argument, **options)


def test_pappers_flat_errors_and_no_redirect(call_v2: Any) -> None:
    server = Server(
        reply(404, {"statusCode": 404, "error": "Not Found", "message": "Introuvable"}),
        lambda: httpx.Response(302, headers={"location": "https://other.test"}),
    )
    with pytest.raises(NotFoundError, match="Introuvable") as caught:
        call_v2(server, "entreprise", siren="999999998")
    assert caught.value.code == "Not Found"
    with pytest.raises(EntrepriseError) as redirected:
        call_v2(server, "suivi_jetons")
    assert redirected.value.status == 302
    assert len(server.requests) == 2


SIGNALS: CompanySignals = {
    "siren": "780129987",
    "health": {
        "status": "active",
        "age_years": 70,
        "has_collective_procedure": False,
        "collective_procedures_count": 0,
        "latest_collective_date": None,
        "latest_collective_nature": None,
        "bodacc_notices_count": 12,
    },
    "financials": {
        "latest_fiscal_year": 2024,
        "public_years_count": 2,
        "confidential_years_count": 0,
        "revenue_eur": 1_200_000.5,
        "net_income_eur": 60_000,
        "revenue_growth_yoy_pct": 20.01,
        "net_margin_pct": 5,
        "is_profitable": True,
        "accounts_confidential": False,
    },
    "governance": {
        "is_legal_entity": True,
        "directors_count": 3,
        "has_recent_director_change_12m": False,
        "latest_director_appointment": "2021-05-04",
        "capital_eur": 37_000,
    },
    "workforce": {
        "is_employer": True,
        "employee_band": "53",
        "employees_min": 10_000,
        "employees_max": None,
        "establishments_count": 9,
    },
    "compliance": {
        "is_diffusible": True,
        "commercial_opt_out": None,
        "tva_number": "FR66780129987",
        "is_ess": False,
        "is_societe_a_mission": None,
        "conventions_collectives_count": 1,
    },
    "documents": {
        "total_public_documents": 4,
        "has_statuts": True,
        "has_annual_accounts": True,
        "latest_filing_date": "2025-06-30",
    },
    "freshness": {
        "corpus_generation": "202612",
        "corpus_date": "2026-12-01",
        "enriched_at": None,
        "stale": False,
        "partial": False,
    },
}
DECISIONS: CourtDecisionsPage = {
    "total": 1,
    "page": 0,
    "page_size": 10,
    "query_used": "780129987",
    "decisions": [
        {
            "id": "5fca",
            "jurisdiction": "cc",
            "chamber": "soc",
            "number": "19-10.001",
            "ecli": None,
            "decision_date": "2020-12-02",
            "solution": "rejet",
            "publication": ["b"],
            "summary": None,
            "themes": ["contrat"],
            "url": "https://www.courdecassation.fr/decision/5fca",
        }
    ],
}


PROPERTIES: CompanyProperties = {
    "parcelles": {
        "total": 1,
        "items": [
            {
                "code_departement": "75",
                "code_commune": "75111",
                "idu": "751110000AB0012",
                "section": "AB",
                "numero": "12",
                "groupe_personne": "5",
            }
        ],
    },
    "locaux": {"total": 1, "items": [{"adresse": "1 RUE A", "nature_local": "LOCAL COMMERCIAL"}]},
}
CONTRACTS: CompanyContracts = {
    "titulaire": {
        "total": 1,
        "items": [
            {
                "id": "1",
                "montant": 150000,
                "date_notification": "2026-03-02",
                "siret": "78012998703591",
                "acheteur": {"siren": "217500016", "siret": "21750001600019", "nom": "VILLE DE PARIS"},
            }
        ],
    },
    "acheteur": {"total": 1, "items": [{"id": "2", "siret": None, "titulaire": None}]},
}
HISTORY: CompanyHistory = {
    "periodes": {"total": 1, "items": [{"date_debut": "2020-01-01", "denomination": "A", "employeur": True}]},
    "predecesseurs": {
        "total": 1,
        "items": [
            {
                "siret": "78012998703591",
                "date_lien": "2020-01-01",
                "transfert_siege": True,
                "continuite_economique": True,
                "etablissement": {"siren": "552100554", "siret": "55210055400013"},
            }
        ],
    },
    "successeurs": {"total": 0, "items": []},
    "siege": {"siret": "78012998703591", "predecesseurs": [], "successeurs": []},
}
GROUP: CompanyGroup = {
    "lei": "L1",
    "parent_direct": {"lei": "L2", "siren": None, "denomination": "B", "pays": "FR", "depuis": "2020-01-01"},
    "parent_ultime": None,
    "exceptions": [{"parent": "ultimate", "motif": "NON_CONSOLIDATING"}],
    "filiales_directes": {"total": 0, "items": []},
    "filiales_ultimes": {"total": 0, "items": []},
}
COMPLIANCE: CompanyCompliance = {
    "annuaire": {"total": 1, "items": [{"est_ess": True, "liste_idcc": ["1486"]}]},
    "finess": {"total": 1, "items": [{"finess_juridique": "750000001", "etablissements": [{"finess": "750000002"}]}]},
    "hatvp": {"total": 1, "items": [{"denomination": "A", "secteurs": ["Industrie"]}]},
    "cnil_dpo": {
        "total": 1,
        "items": [{"type_dpo": "Personne morale", "organisme_designe": {"siren": "552100554", "nom": "B"}}],
    },
    "jade": {"total": 1, "items": [{"id": "J1", "correspondance": "nom"}]},
    "conventions_collectives": [{"idcc": "1486", "etat": "VIGUEUR_ETEN"}],
}
IP: CompanyIp = {
    "marques": {
        "total": 1,
        "items": [{"numero": "1", "titre": "T", "classes": ["12"], "deposants": [{"siren": "780129987", "nom": "A"}]}],
    },
    "brevets": {"total": 0, "items": []},
    "dessins": {"total": 0, "items": []},
}


@pytest.mark.parametrize(
    ("method", "data"),
    [
        ("get_company_signals", SIGNALS),
        ("get_court_decisions", DECISIONS),
        ("get_properties", PROPERTIES),
        ("get_contracts", CONTRACTS),
        ("get_history", HISTORY),
        ("get_group", GROUP),
        ("get_compliance", COMPLIANCE),
        ("get_ip", IP),
    ],
)
def test_intelligence_payloads(call: Any, method: str, data: Any) -> None:
    assert call(Server(reply(200, {"data": data, "meta": {}})), method, SIREN)["data"] == data


NOTICES: list[BodaccNotice] = [
    {
        "id": "C1",
        "famille": "dpc",
        "depot": {
            "date_cloture": "2025-12-31",
            "type_depot": "Comptes annuels",
            "descriptif": "d",
            "confidentiel": True,
        },
    },
    {
        "id": "A2",
        "famille": "vente",
        "date_debut_activite": "2026-01-01",
        "modification": "m",
        "modification_topics": ["head_office", "capital"],
        "vente": {
            "categorie": "c",
            "origine_fonds": "o",
            "prix_euros": 150_000,
            "devise": "EUR",
            "date_acte": "2025-12-20",
            "publicite_legale": "p",
            "opposition": "o",
            "vendeurs": [{"denomination": "V", "siren": SIREN}],
            "acquereurs": [{"denomination": "A"}],
        },
    },
    {
        "id": "A3",
        "famille": "collective",
        "famille_jugement": "f",
        "type_jugement": "annulation",
        "date_cessation_activite": "2025-11-30",
        "avis_precedent": {
            "publication": "A",
            "numero_parution": "20250001",
            "date_parution": "2025-01-02",
            "numero_annonce": "7",
        },
        "annule_par": "A9",
    },
]


def test_bodacc_notices_and_pagination(call: Any) -> None:
    server = Server(
        reply(200, {"data": NOTICES, "meta": {"total": 4, "truncated": True, "next_cursor": "c2"}}),
        reply(200, {"data": [{"id": "A4"}], "meta": {"total": 4, "truncated": False}}),
    )
    first = call(server, "get_bodacc", SIREN, limit=3)
    assert first["data"] == NOTICES
    last = call(server, "get_bodacc", SIREN, limit=3, cursor=first["meta"]["next_cursor"])
    assert last["meta"] == {"total": 4, "truncated": False}
    assert server.requests[0].url.query == b"limit=3"


def test_bodacc_types() -> None:
    server = Server(reply(200, {"data": NOTICES, "meta": {"total": 3}}))
    with EntrepriseClient("ent_test", transport=httpx.MockTransport(server)) as client:
        page = client.get_bodacc(SIREN)
    assert assert_type(page["meta"]["total"], int) == 3
    assert assert_type(page["data"][0]["depot"]["date_cloture"], str) == "2025-12-31"
    assert assert_type(page["data"][1]["vente"]["prix_euros"], int) == 150_000
    assert assert_type(page["data"][1]["modification_topics"], list[str]) == ["head_office", "capital"]


def test_intelligence_types() -> None:
    server = Server(
        reply(200, {"data": SIGNALS, "meta": {}}), reply(200, {"data": DECISIONS, "meta": {"source": "judilibre"}})
    )
    with EntrepriseClient("ent_test", transport=httpx.MockTransport(server)) as client:
        signals = assert_type(client.get_company_signals(SIREN)["data"], CompanySignals)
        assert assert_type(signals["financials"]["revenue_growth_yoy_pct"], float | None) == 20.01
        result = assert_type(client.get_court_decisions(SIREN), CourtDecisionsResponse)
        rulings = assert_type(result["data"], CourtDecisionsPage)
        assert assert_type(rulings["decisions"][0]["themes"], list[str]) == ["contrat"]
        assert assert_type(result["meta"]["source"], CourtDecisionsSource) == "judilibre"


async def _async_court_decisions_types(client: AsyncEntrepriseClient) -> None:
    result = assert_type(await client.get_court_decisions(SIREN), CourtDecisionsResponse)
    assert_type(result["meta"], CourtDecisionsMeta)


def test_local_dataset_types(call: Any) -> None:
    payloads = (PROPERTIES, CONTRACTS, HISTORY, GROUP, COMPLIANCE, IP)
    server = Server(*(reply(200, {"data": data, "meta": {}}) for data in payloads))
    with EntrepriseClient("ent_test", transport=httpx.MockTransport(server)) as client:
        assert_type(client.get_properties(SIREN), LocalDataResponse[CompanyProperties])
        assert_type(client.get_contracts(SIREN), LocalDataResponse[CompanyContracts])
        assert_type(client.get_history(SIREN), LocalDataResponse[CompanyHistory])
        assert_type(client.get_group(SIREN), LocalDataResponse[CompanyGroup])
        assert_type(client.get_compliance(SIREN), LocalDataResponse[CompanyCompliance])
        assert_type(client.get_ip(SIREN), LocalDataResponse[CompanyIp])
    methods = ("get_properties", "get_contracts", "get_history", "get_group", "get_compliance", "get_ip")
    for method, source in zip(methods, get_args(LocalDataSource), strict=False):
        meta: LocalDataMeta = {"source": source, "page": 2, "per_page": 1}
        response = call(Server(reply(200, {"data": {}, "meta": meta})), method, SIREN, page=2, per_page=1)
        assert response["meta"] == meta


async def _async_local_dataset_types(client: AsyncEntrepriseClient) -> None:
    assert_type(await client.get_properties(SIREN), LocalDataResponse[CompanyProperties])
    assert_type(await client.get_contracts(SIREN), LocalDataResponse[CompanyContracts])
    assert_type(await client.get_history(SIREN), LocalDataResponse[CompanyHistory])
    assert_type(await client.get_group(SIREN), LocalDataResponse[CompanyGroup])
    assert_type(await client.get_compliance(SIREN), LocalDataResponse[CompanyCompliance])
    assert_type(await client.get_ip(SIREN), LocalDataResponse[CompanyIp])


def test_local_dataset_meta_and_nullability() -> None:
    meta: LocalDataMeta = {"source": "unavailable", "page": 1, "per_page": 20}
    assert_type(meta["source"], LocalDataSource)
    assert_type(meta["page"], int)
    assert_type(meta["per_page"], int)
    assert_type(CONTRACTS["titulaire"]["items"][0]["siret"], str | None)
    assert_type(HISTORY["predecesseurs"]["items"][0]["siret"], str | None)
    assert_type(HISTORY["predecesseurs"]["items"][0]["etablissement"], LinkedEstablishment | None)
    assert_type(COMPLIANCE["finess"]["items"][0]["finess_juridique"], str)
    assert_type(COMPLIANCE["finess"]["items"][0]["etablissements"], list[HealthFacility])
    assert_type(COMPLIANCE["jade"]["items"][0]["id"], str)
    assert_type(COMPLIANCE["jade"]["items"][0]["correspondance"], Literal["nom"])
    assert_type(COMPLIANCE["conventions_collectives"][0]["idcc"], str)
    assert_type(IP["marques"]["items"][0]["numero"], str)
    assert_type(IP["marques"]["items"][0]["deposants"], list[TitleHolder])
    required: dict[Any, set[str]] = {
        PropertyParcel: set(),
        PropertyPremises: set(),
        PublicContract: {"siret"},
        EstablishmentSuccession: {"siret", "etablissement"},
        GroupEntity: {"lei", "siren", "denomination", "pays", "depuis"},
        GroupException: {"parent", "motif"},
        HealthEntity: {"finess_juridique", "etablissements"},
        AdministrativeDecision: {"id", "correspondance"},
        BlacklistEntry: {"nom", "usurpation", "correspondance"},
        CollectiveAgreement: {"idcc"},
        TitleHolder: {"siren", "nom"},
        ContractParty: set(),
        LinkedEstablishment: set(),
        DpoOrganisation: set(),
        HealthFacility: set(),
        IntellectualProperty: {"numero", "deposants"},
    }
    assert {kind: set(kind.__required_keys__) for kind in required} == required
    nullable = {
        kind.__name__: {name for name, hint in get_type_hints(kind).items() if type(None) in get_args(hint)}
        for kind in required
    }
    assert {name: fields for name, fields in nullable.items() if fields} == {
        "PublicContract": {"siret", "acheteur", "titulaire"},
        "EstablishmentSuccession": {"siret", "etablissement"},
        "GroupEntity": {"siren", "denomination", "pays", "depuis"},
        "TitleHolder": {"nom"},
        "ContractParty": {"siret"},
        "LinkedEstablishment": {"siret"},
        "DpoOrganisation": {"siret"},
    }


def test_v1_local_datasets_keep_the_null_siret_of_a_masked_establishment() -> None:
    party: ContractParty = {"siren": "552100554", "siret": None, "nom": "B"}
    link: EstablishmentSuccession = {"siret": None, "etablissement": {"siren": "552100554", "siret": None}}
    organisation: DpoOrganisation = {"siren": "552100554", "siret": None, "nom": "B"}
    facility: HealthFacility = {"finess": "750000002", "siren": SIREN, "siret": SIRET}
    contracts: CompanyContracts = {
        "titulaire": {"total": 1, "items": [{"id": "M1", "siret": None, "acheteur": party}]},
        "acheteur": {"total": 0, "items": []},
    }
    history: CompanyHistory = {
        "periodes": {"total": 0, "items": []},
        "predecesseurs": {"total": 1, "items": [link]},
        "successeurs": {"total": 0, "items": []},
    }
    compliance: CompanyCompliance = {
        **COMPLIANCE,
        "finess": {"total": 1, "items": [{"finess_juridique": "750000001", "etablissements": [facility]}]},
        "cnil_dpo": {"total": 1, "items": [{"organisme_designe": organisation}]},
    }
    server = Server(*(reply(200, {"data": data, "meta": {}}) for data in (contracts, history, compliance)))
    with EntrepriseClient("ent_test", transport=httpx.MockTransport(server)) as client:
        assert client.get_contracts(SIREN)["data"]["titulaire"]["items"][0].get("acheteur") == party
        assert client.get_history(SIREN)["data"]["predecesseurs"]["items"] == [link]
        found = client.get_compliance(SIREN)["data"]
    assert found["cnil_dpo"]["items"][0].get("organisme_designe") == organisation
    assert found["finess"]["items"][0]["etablissements"] == [facility]


@pytest.mark.parametrize(
    ("method", "argument", "path"),
    [
        ("download_fiche_pdf", SIREN, f"companies/{SIREN}/fiche.pdf"),
        ("download_avis_sirene_pdf", SIREN, f"companies/{SIREN}/avis-sirene.pdf"),
        ("download_document", "a.b+c", "documents/download?token=a.b%2Bc"),
    ],
)
def test_v1_pdfs(call: Any, method: str, argument: Any, path: str) -> None:
    server = Server(pdf_reply, v1_error(404, "not_found"))
    assert call(server, method, argument) == PDF
    assert server.requests[0].url.raw_path.decode() == f"/v1/{path}"
    assert server.requests[0].headers["accept"] == "application/pdf"
    with pytest.raises(NotFoundError):
        call(server, method, argument)


def test_pappers_accounts_documents_and_association(call_v2: Any) -> None:
    accounts = {"2024": [{"date_cloture": "2024-12-31", "sections": [], "ratios": {"BFR": None}}]}
    documents = {"resultats": [], "total": 0, "page": 1}
    association = {"id_association": "W393000078", "denomination": None}
    server = Server(reply(200, accounts), reply(200, documents), reply(200, association), pdf_reply)
    assert call_v2(server, "comptes", SIREN, annee="2023,2024") == accounts
    assert call_v2(server, "search_documents", SIREN, par_page=5) == documents
    assert call_v2(server, "association", id_association="W393000078") == association
    assert call_v2(server, "avis_situation_insee", siret=SIRET) == PDF
    assert [request.url.raw_path.decode() for request in server.requests] == [
        f"/v2/entreprise/comptes?siren={SIREN}&annee=2023%2C2024",
        f"/v2/recherche-documents?siren={SIREN}&par_page=5",
        "/v2/association?id_association=W393000078",
        f"/v2/document/avis_situation_insee?siret={SIRET}",
    ]


def test_pappers_directors_and_publications() -> None:
    directors: PappersPage[PappersDirigeant] = {
        "resultats": [{"nom": "DUPONT", "personne_morale": False, "entreprises": [{"siren": SIREN}]}],
        "total": 1,
        "page": 1,
    }
    publications: PappersPage[PappersPublication] = {
        "resultats": [
            {
                "siren": SIREN,
                "type": "Procédure collective",
                "date": "2025-02-03",
                "contenu": "Procédure collective",
                "entreprise": {"siren": SIREN, "nom_entreprise": "RENAULT SAS"},
            }
        ],
        "total": 1,
        "page": 2,
    }
    server = Server(reply(200, directors), reply(200, publications))
    with PappersClient("ent_test", transport=httpx.MockTransport(server)) as pappers:
        found = pappers.search_directors(q="a&b", nom_dirigeant="dupont", prenom_dirigeant="zoé")
        assert assert_type(found, PappersPage[PappersDirigeant]) == directors
        notices = pappers.search_publications(
            q="vente",
            siren=SIREN,
            type_publication="collective",
            date_publication_min="2025-01-01",
            date_publication_max="2025-12-31",
            page=2,
            par_page=5,
        )
        assert assert_type(notices, PappersPage[PappersPublication]) == publications
        legacy: PappersPublicationCompany = {"siren": SIREN}
        assert legacy.get("nom_entreprise") is None
        notice = notices["resultats"][0]
        assert notice["entreprise"].get("nom_entreprise") == "RENAULT SAS"
    assert [request.url.raw_path.decode() for request in server.requests] == [
        "/v2/recherche-dirigeants?q=a%26b&nom_dirigeant=dupont&prenom_dirigeant=zo%C3%A9",
        f"/v2/recherche-publications?q=vente&siren={SIREN}&type_publication=collective&date_publication_min=2025-01-01"
        + "&date_publication_max=2025-12-31&page=2&par_page=5",
    ]


def test_company_signals_director_sanction_hits_are_typed() -> None:
    hits: list[DirectorSanctionHit] = [
        {
            "registre_id": "11",
            "normalized_name": "GELEE ROSE",
            "confidence": "exact_name_and_birth_month",
            "nom": "GELEE",
            "prenom": "Rose",
            "qualite": "Président de SAS",
            "source": "dg_tresor",
            "verification_required": True,
        },
        {
            "registre_id": "12",
            "normalized_name": "MARTIN ZOE",
            "confidence": "name_homonym_warning",
            "nom": "MARTIN",
            "prenom": "Zoé",
            "qualite": None,
            "source": "dg_tresor",
            "verification_required": True,
        },
    ]
    server = Server(reply(200, {"data": {**SIGNALS, "director_sanction_hits": hits}, "meta": {}}))
    with EntrepriseClient("ent_test", transport=httpx.MockTransport(server)) as client:
        signals = assert_type(client.get_company_signals(SIREN)["data"], CompanySignals)
    received = assert_type(signals["director_sanction_hits"], list[DirectorSanctionHit])
    assert received == hits
    exact, homonym = received
    assert_type(exact["confidence"], Literal["exact_name_and_birth_month", "name_homonym_warning"])
    assert exact["confidence"] == "exact_name_and_birth_month"
    assert homonym["confidence"] == "name_homonym_warning"
