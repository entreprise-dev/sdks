from collections.abc import Sequence

import httpx
from typing_extensions import Self, Unpack

from . import _routes
from ._transport import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT,
    AsyncExportStream,
    AsyncTransport,
    ExportStream,
    SyncTransport,
    checked_key,
    checked_timeout,
)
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

DEFAULT_BASE_URL = "https://api.entreprise.dev/v1"


class EntrepriseClient:
    """Synchronous client for the native `/v1` API."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        headers = {"authorization": f"Bearer {checked_key(api_key)}"}
        client = httpx.Client(base_url=base_url, headers=headers, timeout=checked_timeout(timeout), transport=transport)
        self._transport = SyncTransport(client, api_key, max_retries)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._transport.client.close()

    def get_company(self, siren: str, *, live: bool = False) -> ApiResponse[CompanyProfile]:
        return self._transport.json(_routes.company(siren, live))

    def get_establishment(self, siret: str) -> ApiResponse[Establishment]:
        return self._transport.json(_routes.establishment(siret))

    def establishments(self, siren: str, *, page: int = 1, per_page: int = 20) -> EstablishmentsResponse:
        """Every establishment, open or closed, head office first; `per_page` is at most 100."""
        return self._transport.json(_routes.establishments(siren, page, per_page))

    def search(self, **params: Unpack[SearchParams]) -> SearchResponse:
        """`q` is optional: filters alone are a valid prospection query."""
        return self._transport.json(_routes.search(params))

    def batch_companies(self, sirens: Sequence[str]) -> ApiResponse[list[CompanyProfile]]:
        """1 to 100 SIRENs. Companies that are not found are omitted from `data`."""
        return self._transport.json(_routes.batch_companies(sirens))

    def iter_prospection_export(self, **filters: Unpack[ExportParams]) -> ExportStream[CompanyCard]:
        return self._transport.ndjson(_routes.prospection_export(filters))

    def iter_outreach_export(self, **filters: Unpack[ExportParams]) -> ExportStream[OutreachCompany]:
        """Known opt-outs, natural persons and non-employer property SCIs are excluded."""
        return self._transport.ndjson(_routes.outreach_export(filters))

    def get_directors(self, siren: str) -> ApiResponse[list[Director]]:
        return self._transport.json(_routes.directors(siren))

    def get_financials(self, siren: str) -> ApiResponse[list[FinancialAccount]]:
        return self._transport.json(_routes.financials(siren))

    def get_company_annual_accounts(self, siren: str) -> AnnualAccountsResponse:
        """Accounts filed with the INPI, line by line. A confidential filing is listed without its figures."""
        return self._transport.json(_routes.annual_accounts(siren))

    def get_association(self, id: str) -> ApiResponse[Association]:
        """Takes an RNA number: `W`, a 2-character department code and 7 digits."""
        return self._transport.json(_routes.association(id))

    def search_associations(
        self, q: str, *, departement: str | None = None, active_only: bool = True, page: int = 1, per_page: int = 20
    ) -> AssociationsResponse:
        """Associations by name or purpose; `page` and `per_page` are at most 100."""
        return self._transport.json(_routes.search_associations(q, departement, active_only, page, per_page))

    def get_bodacc(self, siren: str, **params: Unpack[BodaccListParams]) -> ApiResponse[list[BodaccNotice]]:
        """Newest first. Pass `meta.next_cursor` as `cursor` to read the full history."""
        return self._transport.json(_routes.bodacc(siren, params))

    def get_documents(self, siren: str) -> ApiResponse[list[DownloadableDocument]]:
        """Pass a filing's `download_token` to `download_document` within 15 minutes."""
        return self._transport.json(_routes.documents(siren))

    def download_document(self, token: str) -> bytes:
        """Returns the PDF bytes of a filing listed by `get_documents`."""
        return self._transport.content(_routes.download_document(token)).content

    def get_company_signals(self, siren: str, *, live: bool | None = None) -> ApiResponse[CompanySignals]:
        return self._transport.json(_routes.company_signals(siren, live))

    def get_court_decisions(self, siren: str, *, page: int = 0, page_size: int = 10) -> CourtDecisionsResponse:
        """`page` is zero-based; `page_size` is at most 50."""
        return self._transport.json(_routes.court_decisions(siren, page, page_size))

    def get_properties(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyProperties]:
        """Land parcels and premises owned by the company (DGFiP)."""
        return self._transport.json(_routes.properties(siren, page, per_page))

    def get_contracts(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyContracts]:
        """Public contracts won or awarded by the company (DECP)."""
        return self._transport.json(_routes.contracts(siren, page, per_page))

    def get_history(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyHistory]:
        """Past SIRENE values and establishment successions."""
        return self._transport.json(_routes.history(siren, page, per_page))

    def get_group(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyGroup]:
        """Parents and consolidated subsidiaries (GLEIF level 2)."""
        return self._transport.json(_routes.group(siren, page, per_page))

    def get_compliance(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyCompliance]:
        """Annuaire flags, JADE, FINESS, HATVP, CNIL DPO, KALI and AMF/ACPR blacklist."""
        return self._transport.json(_routes.compliance(siren, page, per_page))

    def get_ip(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyIp]:
        """INPI trademarks, patents and designs."""
        return self._transport.json(_routes.ip(siren, page, per_page))

    def download_fiche_pdf(self, siren: str) -> bytes:
        """Returns the PDF bytes of the company summary."""
        return self._transport.content(_routes.fiche_pdf(siren)).content

    def download_avis_sirene_pdf(self, siren: str) -> bytes:
        """Returns the PDF bytes of the SIRENE status notice."""
        return self._transport.content(_routes.avis_sirene_pdf(siren)).content

    def list_webhooks(self) -> ApiResponse[list[Webhook]]:
        return self._transport.json(_routes.webhooks())

    def create_webhook(
        self, url: str, *, event_types: Sequence[WebhookEvent] | None = None
    ) -> ApiResponse[CreatedWebhook]:
        """The signing secret is only returned by this call."""
        return self._transport.json(_routes.create_webhook(url, event_types))

    def delete_webhook(self, webhook_id: str) -> ApiResponse[Deleted]:
        return self._transport.json(_routes.delete_webhook(webhook_id))

    def list_watches(self) -> ApiResponse[list[Watch]]:
        return self._transport.json(_routes.watches())

    def create_watch(
        self, siren: str, *, webhook_id: str | None = None, email_to: str | None = None
    ) -> ApiResponse[Watch]:
        """Defaults to the first active webhook. Watching a company again moves it to the given target."""
        return self._transport.json(_routes.create_watch(siren, webhook_id, email_to))

    def watch_companies_bulk(
        self, sirens: Sequence[str], *, webhook_id: str | None = None, email_to: str | None = None
    ) -> ApiResponse[BulkWatchResult]:
        """Watches 1 to 100 companies at once, with the same default target as `create_watch`."""
        return self._transport.json(_routes.watch_companies_bulk(sirens, webhook_id, email_to))

    def delete_watch(self, siren: str) -> ApiResponse[Deleted]:
        return self._transport.json(_routes.delete_watch(siren))

    def list_alerts(self) -> ApiResponse[list[SavedAlert]]:
        return self._transport.json(_routes.alerts())

    def create_alert(self, **params: Unpack[CreateAlertParams]) -> ApiResponse[SavedAlert]:
        """Needs at least one filter, or `wildcard=True` to follow every company."""
        return self._transport.json(_routes.create_alert(params))

    def delete_alert(self, alert_id: str) -> ApiResponse[Deleted]:
        return self._transport.json(_routes.delete_alert(alert_id))

    def list_alert_deliveries(self, alert_id: str) -> ApiResponse[list[AlertDelivery]]:
        """The latest 50 matches of an alert, with their delivery status."""
        return self._transport.json(_routes.alert_deliveries(alert_id))

    def account_usage(self) -> ApiResponse[AccountUsage]:
        return self._transport.json(_routes.account_usage())


class AsyncEntrepriseClient:
    """Asynchronous client for the native `/v1` API."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        headers = {"authorization": f"Bearer {checked_key(api_key)}"}
        client = httpx.AsyncClient(
            base_url=base_url, headers=headers, timeout=checked_timeout(timeout), transport=transport
        )
        self._transport = AsyncTransport(client, api_key, max_retries)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._transport.client.aclose()

    async def get_company(self, siren: str, *, live: bool = False) -> ApiResponse[CompanyProfile]:
        return await self._transport.json(_routes.company(siren, live))

    async def get_establishment(self, siret: str) -> ApiResponse[Establishment]:
        return await self._transport.json(_routes.establishment(siret))

    async def establishments(self, siren: str, *, page: int = 1, per_page: int = 20) -> EstablishmentsResponse:
        """Every establishment, open or closed, head office first; `per_page` is at most 100."""
        return await self._transport.json(_routes.establishments(siren, page, per_page))

    async def search(self, **params: Unpack[SearchParams]) -> SearchResponse:
        """`q` is optional: filters alone are a valid prospection query."""
        return await self._transport.json(_routes.search(params))

    async def batch_companies(self, sirens: Sequence[str]) -> ApiResponse[list[CompanyProfile]]:
        """1 to 100 SIRENs. Companies that are not found are omitted from `data`."""
        return await self._transport.json(_routes.batch_companies(sirens))

    def iter_prospection_export(self, **filters: Unpack[ExportParams]) -> AsyncExportStream[CompanyCard]:
        return self._transport.ndjson(_routes.prospection_export(filters))

    def iter_outreach_export(self, **filters: Unpack[ExportParams]) -> AsyncExportStream[OutreachCompany]:
        """Known opt-outs, natural persons and non-employer property SCIs are excluded."""
        return self._transport.ndjson(_routes.outreach_export(filters))

    async def get_directors(self, siren: str) -> ApiResponse[list[Director]]:
        return await self._transport.json(_routes.directors(siren))

    async def get_financials(self, siren: str) -> ApiResponse[list[FinancialAccount]]:
        return await self._transport.json(_routes.financials(siren))

    async def get_company_annual_accounts(self, siren: str) -> AnnualAccountsResponse:
        """Accounts filed with the INPI, line by line. A confidential filing is listed without its figures."""
        return await self._transport.json(_routes.annual_accounts(siren))

    async def get_association(self, id: str) -> ApiResponse[Association]:
        """Takes an RNA number: `W`, a 2-character department code and 7 digits."""
        return await self._transport.json(_routes.association(id))

    async def search_associations(
        self, q: str, *, departement: str | None = None, active_only: bool = True, page: int = 1, per_page: int = 20
    ) -> AssociationsResponse:
        """Associations by name or purpose; `page` and `per_page` are at most 100."""
        return await self._transport.json(_routes.search_associations(q, departement, active_only, page, per_page))

    async def get_bodacc(self, siren: str, **params: Unpack[BodaccListParams]) -> ApiResponse[list[BodaccNotice]]:
        """Newest first. Pass `meta.next_cursor` as `cursor` to read the full history."""
        return await self._transport.json(_routes.bodacc(siren, params))

    async def get_documents(self, siren: str) -> ApiResponse[list[DownloadableDocument]]:
        """Pass a filing's `download_token` to `download_document` within 15 minutes."""
        return await self._transport.json(_routes.documents(siren))

    async def download_document(self, token: str) -> bytes:
        """Returns the PDF bytes of a filing listed by `get_documents`."""
        return (await self._transport.content(_routes.download_document(token))).content

    async def get_company_signals(self, siren: str, *, live: bool | None = None) -> ApiResponse[CompanySignals]:
        return await self._transport.json(_routes.company_signals(siren, live))

    async def get_court_decisions(self, siren: str, *, page: int = 0, page_size: int = 10) -> CourtDecisionsResponse:
        """`page` is zero-based; `page_size` is at most 50."""
        return await self._transport.json(_routes.court_decisions(siren, page, page_size))

    async def get_properties(
        self, siren: str, *, page: int = 1, per_page: int = 20
    ) -> LocalDataResponse[CompanyProperties]:
        """Land parcels and premises owned by the company (DGFiP)."""
        return await self._transport.json(_routes.properties(siren, page, per_page))

    async def get_contracts(
        self, siren: str, *, page: int = 1, per_page: int = 20
    ) -> LocalDataResponse[CompanyContracts]:
        """Public contracts won or awarded by the company (DECP)."""
        return await self._transport.json(_routes.contracts(siren, page, per_page))

    async def get_history(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyHistory]:
        """Past SIRENE values and establishment successions."""
        return await self._transport.json(_routes.history(siren, page, per_page))

    async def get_group(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyGroup]:
        """Parents and consolidated subsidiaries (GLEIF level 2)."""
        return await self._transport.json(_routes.group(siren, page, per_page))

    async def get_compliance(
        self, siren: str, *, page: int = 1, per_page: int = 20
    ) -> LocalDataResponse[CompanyCompliance]:
        """Annuaire flags, JADE, FINESS, HATVP, CNIL DPO, KALI and AMF/ACPR blacklist."""
        return await self._transport.json(_routes.compliance(siren, page, per_page))

    async def get_ip(self, siren: str, *, page: int = 1, per_page: int = 20) -> LocalDataResponse[CompanyIp]:
        """INPI trademarks, patents and designs."""
        return await self._transport.json(_routes.ip(siren, page, per_page))

    async def download_fiche_pdf(self, siren: str) -> bytes:
        """Returns the PDF bytes of the company summary."""
        return (await self._transport.content(_routes.fiche_pdf(siren))).content

    async def download_avis_sirene_pdf(self, siren: str) -> bytes:
        """Returns the PDF bytes of the SIRENE status notice."""
        return (await self._transport.content(_routes.avis_sirene_pdf(siren))).content

    async def list_webhooks(self) -> ApiResponse[list[Webhook]]:
        return await self._transport.json(_routes.webhooks())

    async def create_webhook(
        self, url: str, *, event_types: Sequence[WebhookEvent] | None = None
    ) -> ApiResponse[CreatedWebhook]:
        """The signing secret is only returned by this call."""
        return await self._transport.json(_routes.create_webhook(url, event_types))

    async def delete_webhook(self, webhook_id: str) -> ApiResponse[Deleted]:
        return await self._transport.json(_routes.delete_webhook(webhook_id))

    async def list_watches(self) -> ApiResponse[list[Watch]]:
        return await self._transport.json(_routes.watches())

    async def create_watch(
        self, siren: str, *, webhook_id: str | None = None, email_to: str | None = None
    ) -> ApiResponse[Watch]:
        """Defaults to the first active webhook. Watching a company again moves it to the given target."""
        return await self._transport.json(_routes.create_watch(siren, webhook_id, email_to))

    async def watch_companies_bulk(
        self, sirens: Sequence[str], *, webhook_id: str | None = None, email_to: str | None = None
    ) -> ApiResponse[BulkWatchResult]:
        """Watches 1 to 100 companies at once, with the same default target as `create_watch`."""
        return await self._transport.json(_routes.watch_companies_bulk(sirens, webhook_id, email_to))

    async def delete_watch(self, siren: str) -> ApiResponse[Deleted]:
        return await self._transport.json(_routes.delete_watch(siren))

    async def list_alerts(self) -> ApiResponse[list[SavedAlert]]:
        return await self._transport.json(_routes.alerts())

    async def create_alert(self, **params: Unpack[CreateAlertParams]) -> ApiResponse[SavedAlert]:
        """Needs at least one filter, or `wildcard=True` to follow every company."""
        return await self._transport.json(_routes.create_alert(params))

    async def delete_alert(self, alert_id: str) -> ApiResponse[Deleted]:
        return await self._transport.json(_routes.delete_alert(alert_id))

    async def list_alert_deliveries(self, alert_id: str) -> ApiResponse[list[AlertDelivery]]:
        """The latest 50 matches of an alert, with their delivery status."""
        return await self._transport.json(_routes.alert_deliveries(alert_id))

    async def account_usage(self) -> ApiResponse[AccountUsage]:
        return await self._transport.json(_routes.account_usage())
