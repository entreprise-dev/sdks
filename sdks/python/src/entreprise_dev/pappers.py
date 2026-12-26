from collections.abc import Mapping
from typing import Any

import httpx
from typing_extensions import Self, Unpack

from ._transport import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT,
    AsyncTransport,
    Route,
    SyncTransport,
    checked_key,
    checked_timeout,
)
from .types import (
    PappersAssociation,
    PappersCompteAnnuel,
    PappersDirectorsParams,
    PappersDirigeant,
    PappersDocument,
    PappersDocumentsParams,
    PappersEntreprise,
    PappersPage,
    PappersPublication,
    PappersPublicationsParams,
    PappersRecherche,
    PappersRechercheParams,
    PappersSuggestions,
    PappersSuiviJetons,
)

DEFAULT_BASE_URL = "https://compat.entreprise.dev/v2"


class PappersClient:
    """Synchronous client compatible with the Pappers v2 API. Not affiliated with Pappers."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        headers = {"api-key": checked_key(api_key)}
        client = httpx.Client(base_url=base_url, headers=headers, timeout=checked_timeout(timeout), transport=transport)
        self._transport = SyncTransport(client, api_key, max_retries)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._transport.client.close()

    def entreprise(self, *, siren: str | None = None, siret: str | None = None, **params: Any) -> PappersEntreprise:
        """When both identifiers are given, `siret` takes precedence."""
        route: Route[PappersEntreprise] = Route(
            "/entreprise", query={"siren": siren, "siret": siret, **params}, idempotent=False
        )
        return self._transport.json(route)

    def recherche(self, **params: Unpack[PappersRechercheParams]) -> PappersRecherche:
        """Any filter that is not a known parameter is refused with a 400."""
        route: Route[PappersRecherche] = Route("/recherche", query=params, idempotent=False)
        return self._transport.json(route)

    def search_directors(self, **params: Unpack[PappersDirectorsParams]) -> PappersPage[PappersDirigeant]:
        route: Route[PappersPage[PappersDirigeant]] = Route("/recherche-dirigeants", query=params, idempotent=False)
        return self._transport.json(route)

    def search_publications(self, **params: Unpack[PappersPublicationsParams]) -> PappersPage[PappersPublication]:
        route: Route[PappersPage[PappersPublication]] = Route("/recherche-publications", query=params, idempotent=False)
        return self._transport.json(route)

    def search_documents(self, siren: str, **params: Unpack[PappersDocumentsParams]) -> PappersPage[PappersDocument]:
        """The documents filed by one company."""
        route: Route[PappersPage[PappersDocument]] = Route(
            "/recherche-documents", query={"siren": siren, **params}, idempotent=False
        )
        return self._transport.json(route)

    def comptes(self, siren: str, *, annee: str | int | None = None) -> dict[str, list[PappersCompteAnnuel]]:
        """The annual accounts by fiscal year; `annee` is a comma-separated list of years."""
        route: Route[dict[str, list[PappersCompteAnnuel]]] = Route(
            "/entreprise/comptes", query={"siren": siren, "annee": annee}, idempotent=False
        )
        return self._transport.json(route)

    def association(
        self, *, id_association: str | None = None, siren: str | None = None, siret: str | None = None
    ) -> PappersAssociation:
        """Takes one identifier."""
        route: Route[PappersAssociation] = Route(
            "/association",
            query={"id_association": id_association, "siren": siren, "siret": siret},
            idempotent=False,
        )
        return self._transport.json(route)

    def suggestions(self, q: str, *, longueur: int | None = None, cibles: str | None = None) -> PappersSuggestions:
        """`cibles` is a comma-separated list of targets."""
        route: Route[PappersSuggestions] = Route("/suggestions", query={"q": q, "longueur": longueur, "cibles": cibles})
        return self._transport.json(route)

    def suivi_jetons(self) -> PappersSuiviJetons:
        route: Route[PappersSuiviJetons] = Route("/suivi-jetons")
        return self._transport.json(route)

    def document_statuts(
        self, siren: str | None = None, *, siret: str | None = None, annee: int | None = None
    ) -> bytes:
        """Returns the PDF bytes of the latest articles, or of those of the given year."""
        return self._pdf("/document/statuts", {"siren": siren, "siret": siret, "annee": annee})

    def document_comptes_annuels(
        self, siren: str | None = None, *, siret: str | None = None, annee: int | None = None
    ) -> bytes:
        """Returns the PDF bytes of the latest accounts, or of the given fiscal year."""
        return self._pdf("/document/comptes-annuels", {"siren": siren, "siret": siret, "annee": annee})

    def document_telechargement(self, token: str) -> bytes:
        """Returns the PDF bytes of the filing whose `token` was listed by `entreprise`."""
        return self._pdf("/document/telechargement", {"token": token})

    def extrait_pappers(self, siren: str | None = None, *, siret: str | None = None) -> bytes:
        """Returns the PDF bytes of the Entreprise.dev company summary."""
        return self._pdf("/document/extrait_pappers", {"siren": siren, "siret": siret})

    def extrait_inpi(self, siren: str | None = None, *, siret: str | None = None) -> bytes:
        """Returns the PDF bytes of the same summary, which is not the official INPI extract."""
        return self._pdf("/document/extrait_inpi", {"siren": siren, "siret": siret})

    def avis_situation_insee(self, siren: str | None = None, *, siret: str | None = None) -> bytes:
        """Returns the PDF bytes for the head office of `siren`, or for the establishment `siret`."""
        return self._pdf("/document/avis_situation_insee", {"siren": siren, "siret": siret})

    def _pdf(self, path: str, query: Mapping[str, Any]) -> bytes:
        route: Route[bytes] = Route(path, query=query, accept="application/pdf", idempotent=False)
        return self._transport.content(route).content


class AsyncPappersClient:
    """Asynchronous client compatible with the Pappers v2 API. Not affiliated with Pappers."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        headers = {"api-key": checked_key(api_key)}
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

    async def entreprise(
        self, *, siren: str | None = None, siret: str | None = None, **params: Any
    ) -> PappersEntreprise:
        """When both identifiers are given, `siret` takes precedence."""
        route: Route[PappersEntreprise] = Route(
            "/entreprise", query={"siren": siren, "siret": siret, **params}, idempotent=False
        )
        return await self._transport.json(route)

    async def recherche(self, **params: Unpack[PappersRechercheParams]) -> PappersRecherche:
        """Any filter that is not a known parameter is refused with a 400."""
        route: Route[PappersRecherche] = Route("/recherche", query=params, idempotent=False)
        return await self._transport.json(route)

    async def search_directors(self, **params: Unpack[PappersDirectorsParams]) -> PappersPage[PappersDirigeant]:
        route: Route[PappersPage[PappersDirigeant]] = Route("/recherche-dirigeants", query=params, idempotent=False)
        return await self._transport.json(route)

    async def search_publications(self, **params: Unpack[PappersPublicationsParams]) -> PappersPage[PappersPublication]:
        route: Route[PappersPage[PappersPublication]] = Route("/recherche-publications", query=params, idempotent=False)
        return await self._transport.json(route)

    async def search_documents(
        self, siren: str, **params: Unpack[PappersDocumentsParams]
    ) -> PappersPage[PappersDocument]:
        """The documents filed by one company."""
        route: Route[PappersPage[PappersDocument]] = Route(
            "/recherche-documents", query={"siren": siren, **params}, idempotent=False
        )
        return await self._transport.json(route)

    async def comptes(self, siren: str, *, annee: str | int | None = None) -> dict[str, list[PappersCompteAnnuel]]:
        """The annual accounts by fiscal year; `annee` is a comma-separated list of years."""
        route: Route[dict[str, list[PappersCompteAnnuel]]] = Route(
            "/entreprise/comptes", query={"siren": siren, "annee": annee}, idempotent=False
        )
        return await self._transport.json(route)

    async def association(
        self, *, id_association: str | None = None, siren: str | None = None, siret: str | None = None
    ) -> PappersAssociation:
        """Takes one identifier."""
        route: Route[PappersAssociation] = Route(
            "/association",
            query={"id_association": id_association, "siren": siren, "siret": siret},
            idempotent=False,
        )
        return await self._transport.json(route)

    async def suggestions(
        self, q: str, *, longueur: int | None = None, cibles: str | None = None
    ) -> PappersSuggestions:
        """`cibles` is a comma-separated list of targets."""
        route: Route[PappersSuggestions] = Route("/suggestions", query={"q": q, "longueur": longueur, "cibles": cibles})
        return await self._transport.json(route)

    async def suivi_jetons(self) -> PappersSuiviJetons:
        route: Route[PappersSuiviJetons] = Route("/suivi-jetons")
        return await self._transport.json(route)

    async def document_statuts(
        self, siren: str | None = None, *, siret: str | None = None, annee: int | None = None
    ) -> bytes:
        """Returns the PDF bytes of the latest articles, or of those of the given year."""
        return await self._pdf("/document/statuts", {"siren": siren, "siret": siret, "annee": annee})

    async def document_comptes_annuels(
        self, siren: str | None = None, *, siret: str | None = None, annee: int | None = None
    ) -> bytes:
        """Returns the PDF bytes of the latest accounts, or of the given fiscal year."""
        return await self._pdf("/document/comptes-annuels", {"siren": siren, "siret": siret, "annee": annee})

    async def document_telechargement(self, token: str) -> bytes:
        """Returns the PDF bytes of the filing whose `token` was listed by `entreprise`."""
        return await self._pdf("/document/telechargement", {"token": token})

    async def extrait_pappers(self, siren: str | None = None, *, siret: str | None = None) -> bytes:
        """Returns the PDF bytes of the Entreprise.dev company summary."""
        return await self._pdf("/document/extrait_pappers", {"siren": siren, "siret": siret})

    async def extrait_inpi(self, siren: str | None = None, *, siret: str | None = None) -> bytes:
        """Returns the PDF bytes of the same summary, which is not the official INPI extract."""
        return await self._pdf("/document/extrait_inpi", {"siren": siren, "siret": siret})

    async def avis_situation_insee(self, siren: str | None = None, *, siret: str | None = None) -> bytes:
        """Returns the PDF bytes for the head office of `siren`, or for the establishment `siret`."""
        return await self._pdf("/document/avis_situation_insee", {"siren": siren, "siret": siret})

    async def _pdf(self, path: str, query: Mapping[str, Any]) -> bytes:
        route: Route[bytes] = Route(path, query=query, accept="application/pdf", idempotent=False)
        return (await self._transport.content(route)).content
