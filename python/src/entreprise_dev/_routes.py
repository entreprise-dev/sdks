import re
from collections.abc import Sequence
from typing import Any
from urllib.parse import quote

from ._transport import Route
from .types import (
    AccountUsage,
    AlertDelivery,
    AnnualAccountsResponse,
    ApiResponse,
    Association,
    AssociationsResponse,
    BodaccListParams,
    BodaccNotice,
    BulkWatchResult,
    CompanyCard,
    CompanyCompliance,
    CompanyContracts,
    CompanyGroup,
    CompanyHistory,
    CompanyIp,
    CompanyProfile,
    CompanyProperties,
    CompanySignals,
    CourtDecisionsResponse,
    CreateAlertParams,
    CreatedWebhook,
    Deleted,
    Director,
    DownloadableDocument,
    Establishment,
    EstablishmentsResponse,
    ExportParams,
    FinancialAccount,
    LocalDataResponse,
    OutreachCompany,
    SavedAlert,
    SearchParams,
    SearchResponse,
    Watch,
    Webhook,
    WebhookEvent,
)


def _digits(value: str, length: int, label: str) -> str:
    if not re.fullmatch(rf"[0-9]{{{length}}}", value):
        raise ValueError(f"{label} must be exactly {length} digits")
    return value


def _rna_number(value: str) -> str:
    rna = value.strip().upper()
    if not re.fullmatch(r"W[0-9A-Z]{2}[0-9]{7}", rna):
        raise ValueError("id must be an RNA number, such as W751234567: for a SIREN, use PappersClient.association")
    return rna


def _company_path(siren: str, section: str = "") -> str:
    return f"/companies/{_digits(siren, 9, 'siren')}{section}"


def company(siren: str, live: bool) -> Route[ApiResponse[CompanyProfile]]:
    return Route(_company_path(siren), query={"live": True} if live else None, idempotent=False)


def establishment(siret: str) -> Route[ApiResponse[Establishment]]:
    return Route(f"/establishments/{_digits(siret, 14, 'siret')}", idempotent=False)


def establishments(siren: str, page: int, per_page: int) -> Route[EstablishmentsResponse]:
    query = {"page": page, "per_page": per_page}
    return Route(_company_path(siren, "/establishments"), query=query, idempotent=False)


def search(params: SearchParams) -> Route[SearchResponse]:
    return Route("/search", query=params, idempotent=False)


def batch_companies(sirens: Sequence[str]) -> Route[ApiResponse[list[CompanyProfile]]]:
    body = {"sirens": [_digits(siren, 9, "siren") for siren in sirens]}
    return Route("/companies/batch", method="POST", body=body, idempotent=False)


def prospection_export(filters: ExportParams) -> Route[CompanyCard]:
    return Route(
        "/prospection/export",
        query={**filters, "format": "ndjson"},
        accept="application/x-ndjson",
        idempotent=False,
    )


def outreach_export(filters: ExportParams) -> Route[OutreachCompany]:
    return Route(
        "/prospection/export",
        query={**filters, "format": "outreach_jsonl"},
        accept="application/x-ndjson",
        idempotent=False,
    )


def directors(siren: str) -> Route[ApiResponse[list[Director]]]:
    return Route(_company_path(siren, "/directors"), idempotent=False)


def financials(siren: str) -> Route[ApiResponse[list[FinancialAccount]]]:
    return Route(_company_path(siren, "/financials"), idempotent=False)


def annual_accounts(siren: str) -> Route[AnnualAccountsResponse]:
    return Route(_company_path(siren, "/accounts"), idempotent=False)


def association(rna: str) -> Route[ApiResponse[Association]]:
    return Route(f"/associations/{_rna_number(rna)}", idempotent=False)


def search_associations(
    q: str, departement: str | None, active_only: bool, page: int, per_page: int
) -> Route[AssociationsResponse]:
    query = {"q": q, "departement": departement, "active_only": active_only, "page": page, "per_page": per_page}
    return Route("/associations/search", query=query, idempotent=False)


def bodacc(siren: str, params: BodaccListParams) -> Route[ApiResponse[list[BodaccNotice]]]:
    return Route(_company_path(siren, "/bodacc"), query=params, idempotent=False)


def documents(siren: str) -> Route[ApiResponse[list[DownloadableDocument]]]:
    return Route(_company_path(siren, "/documents"), idempotent=False)


def download_document(token: str) -> Route[bytes]:
    return Route("/documents/download", query={"token": token}, accept="application/pdf", idempotent=False)


def company_signals(siren: str, live: bool | None) -> Route[ApiResponse[CompanySignals]]:
    return Route(_company_path(siren, "/signals"), query=None if live is None else {"live": live}, idempotent=False)


def court_decisions(siren: str, page: int, page_size: int) -> Route[CourtDecisionsResponse]:
    return Route(
        _company_path(siren, "/court-decisions"),
        query={"page": page, "page_size": page_size},
        idempotent=False,
    )


def _dataset(siren: str, name: str, page: int, per_page: int) -> Route[Any]:
    return Route(_company_path(siren, f"/{name}"), query={"page": page, "per_page": per_page}, idempotent=False)


def properties(siren: str, page: int, per_page: int) -> Route[LocalDataResponse[CompanyProperties]]:
    return _dataset(siren, "properties", page, per_page)


def contracts(siren: str, page: int, per_page: int) -> Route[LocalDataResponse[CompanyContracts]]:
    return _dataset(siren, "contracts", page, per_page)


def history(siren: str, page: int, per_page: int) -> Route[LocalDataResponse[CompanyHistory]]:
    return _dataset(siren, "history", page, per_page)


def group(siren: str, page: int, per_page: int) -> Route[LocalDataResponse[CompanyGroup]]:
    return _dataset(siren, "group", page, per_page)


def compliance(siren: str, page: int, per_page: int) -> Route[LocalDataResponse[CompanyCompliance]]:
    return _dataset(siren, "compliance", page, per_page)


def ip(siren: str, page: int, per_page: int) -> Route[LocalDataResponse[CompanyIp]]:
    return _dataset(siren, "ip", page, per_page)


def fiche_pdf(siren: str) -> Route[bytes]:
    return Route(_company_path(siren, "/fiche.pdf"), accept="application/pdf", idempotent=False)


def avis_sirene_pdf(siren: str) -> Route[bytes]:
    return Route(_company_path(siren, "/avis-sirene.pdf"), accept="application/pdf", idempotent=False)


def webhooks() -> Route[ApiResponse[list[Webhook]]]:
    return Route("/webhooks")


def create_webhook(url: str, event_types: Sequence[WebhookEvent] | None) -> Route[ApiResponse[CreatedWebhook]]:
    body: dict[str, Any] = {"url": url}
    if event_types is not None:
        body["event_types"] = list(event_types)
    return Route("/webhooks", method="POST", body=body, idempotent=False)


def delete_webhook(webhook_id: str) -> Route[ApiResponse[Deleted]]:
    return Route(f"/webhooks/{quote(webhook_id, safe='')}", method="DELETE", idempotent=False)


def watches() -> Route[ApiResponse[list[Watch]]]:
    return Route("/watches")


def _watch_target(webhook_id: str | None, email_to: str | None) -> dict[str, str]:
    target = {"webhook_id": webhook_id, "email_to": email_to}
    return {name: value for name, value in target.items() if value is not None}


def create_watch(siren: str, webhook_id: str | None, email_to: str | None) -> Route[ApiResponse[Watch]]:
    body = {"siren": _digits(siren, 9, "siren"), **_watch_target(webhook_id, email_to)}
    return Route("/watches", method="POST", body=body, idempotent=False)


def watch_companies_bulk(
    sirens: Sequence[str], webhook_id: str | None, email_to: str | None
) -> Route[ApiResponse[BulkWatchResult]]:
    body = {"sirens": [_digits(siren, 9, "siren") for siren in sirens], **_watch_target(webhook_id, email_to)}
    return Route("/watches/bulk", method="POST", body=body, idempotent=False)


def delete_watch(siren: str) -> Route[ApiResponse[Deleted]]:
    return Route(f"/watches/{_digits(siren, 9, 'siren')}", method="DELETE", idempotent=False)


def alerts() -> Route[ApiResponse[list[SavedAlert]]]:
    return Route("/alerts")


def create_alert(params: CreateAlertParams) -> Route[ApiResponse[SavedAlert]]:
    return Route("/alerts", method="POST", body=params, idempotent=False)


def delete_alert(alert_id: str) -> Route[ApiResponse[Deleted]]:
    return Route(f"/alerts/{quote(alert_id, safe='')}", method="DELETE", idempotent=False)


def alert_deliveries(alert_id: str) -> Route[ApiResponse[list[AlertDelivery]]]:
    return Route(f"/alerts/{quote(alert_id, safe='')}/deliveries")


def account_usage() -> Route[ApiResponse[AccountUsage]]:
    return Route("/account/usage")
