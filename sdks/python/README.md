# Entreprise.dev Python SDK

The official Python SDK for [Entreprise.dev](https://entreprise.dev), the French company data API: SIRENE, INPI, BODACC and court decisions behind one key.

- **Sync and async.** The same methods on both clients, built on `httpx`.
- **Typed end to end.** Filters, responses and errors, with `py.typed`. Python 3.10+.
- **Safe by default.** Timeouts, bounded retries, no duplicate writes, no API key in errors.

## Install

```bash
pip install entreprise-dev  # or: uv add entreprise-dev
```

## Quickstart

Create a key in the [dashboard](https://entreprise.dev/dashboard/cles), then:

```python
import os
from entreprise_dev import EntrepriseClient

client = EntrepriseClient(os.environ["ENTREPRISE_API_KEY"])

company = client.get_company("780129987")["data"]
print(company["denomination"])  # RENAULT SAS
```

Call `client.close()` when done, or let a context manager do it: `with EntrepriseClient(api_key) as client:`.

### Async

```python
import asyncio
from entreprise_dev import AsyncEntrepriseClient


async def main() -> None:
    async with AsyncEntrepriseClient(os.environ["ENTREPRISE_API_KEY"]) as client:
        renault, edf = await asyncio.gather(client.get_company("780129987"), client.get_company("552081317"))
        async for lead in client.iter_outreach_export(departments=["75"], max_rows=100):
            print(lead["company_name"])


asyncio.run(main())
```

## Migrate from Pappers

Change the base URL and the key. Core endpoints, paths and response schemas match. Pappers-only filters we cannot apply, such as `region` or `capital_min`, return an explicit `400` error instead of being silently ignored: see [Pappers compatibility](https://entreprise.dev/docs/pappers) and the [migration guide](https://entreprise.dev/migration.md).

```diff
- BASE_URL = "https://api.pappers.fr/v2"
+ BASE_URL = "https://compat.entreprise.dev/v2"
```

Or use the typed client, also available as `AsyncPappersClient`:

```python
from entreprise_dev import PappersClient

with PappersClient(os.environ["ENTREPRISE_API_KEY"]) as pappers:
    entreprise = pappers.entreprise(siren="780129987")
    results = pappers.recherche(q="renault", par_page=10)
    statuts = pappers.document_statuts("780129987")  # bytes
```

Beneficial owners are not served. Entreprise.dev is independent and not affiliated with Pappers.

## Usage

### Signals

Health, public ratios, governance, workforce and compliance, computed for you.

```python
signals = client.get_company_signals("780129987")["data"]
print(signals["health"]["status"], signals["financials"]["net_margin_pct"])
```

`None` always means unknown, never zero or false.

### Batch

Up to 100 companies per call. Companies that are not found are omitted.

```python
companies = client.batch_companies(["780129987", "552081317"])["data"]
```

### Search

Filters work with or without `q`. Follow `next_cursor` for the next page.

```python
from entreprise_dev.types import ProspectionFilters

filters: ProspectionFilters = {"naf": ["62.01Z"], "departments": ["75", "92"], "creation_year_min": 2020}

page = client.search(**filters, per_page=100, facets=True)
print(page["total"])
while cursor := page["next_cursor"]:
    page = client.search(**filters, per_page=100, cursor=cursor)
```

### Prospection

Streams active legal entities without a known opt-out, one row at a time. Needs the `exports:read` scope.

```python
for lead in client.iter_outreach_export(**filters, max_rows=500):
    print(lead["siren"], lead["company_name"])
```

You remain responsible for informing contacts and honouring objections (GDPR). `iter_prospection_export` returns every match, without that filtering. An export stops at your remaining monthly row quota: compare the rows received with the `total` of a search.

### Documents

```python
from pathlib import Path

for document in client.get_documents("780129987")["data"]:
    if token := document["download_token"]:
        Path(f"{document['id']}.pdf").write_bytes(client.download_document(token))

Path("fiche.pdf").write_bytes(client.download_fiche_pdf("780129987"))
```

### Webhooks

```python
webhook = client.create_webhook(
    "https://example.com/webhooks/entreprise",
    event_types=["company.collective_procedure", "company.director_changed"],
)["data"]
client.create_watch("780129987", webhook_id=webhook["id"])
```

Store `webhook["signing_secret"]`: it is returned once. Then [verify every signature](https://entreprise.dev/webhooks.md).

### Alerts

Follow a market instead of a list of companies. Filters are cumulative.

```python
alert = client.create_alert(
    name="Insolvencies in Paris restaurants",
    event_types=["procedure_collective"],
    naf_prefixes=["56.10A"],
    departements=["75"],
    channel_type="email",  # or "webhook" with webhook_id
    email_to="alerts@example.com",
)["data"]
deliveries = client.list_alert_deliveries(alert["id"])["data"]
```

Watch up to 100 known companies in one call:

```python
result = client.watch_companies_bulk(["780129987", "552081317"], email_to="alerts@example.com")["data"]
print(result["added"], result["skipped"], result["invalid"])
```

### Everything else

| Method | Returns |
| --- | --- |
| `get_company(siren, live=True)` | Profile enriched from the official registers |
| `get_establishment(siret)` | One establishment |
| `get_directors`, `get_financials`, `get_bodacc` | One section of the profile |
| `get_court_decisions(siren, page=0, page_size=10)` | Judilibre decisions, `page` starts at 0 |
| `download_avis_sirene_pdf(siren)` | SIRENE status notice |
| `list_webhooks`, `delete_webhook`, `list_watches`, `delete_watch`, `list_alerts`, `delete_alert` | Monitoring |
| `account_usage()` | Credits and exported rows this month |

## Errors

```python
from entreprise_dev import EntrepriseError, NotFoundError, RateLimitError

try:
    client.get_company("780129987")
except NotFoundError:
    print("Unknown or non-diffusible company")
except RateLimitError as error:
    print(f"Retry in {error.retry_after} s")
except EntrepriseError as error:
    print(error.code, error.request_id)
```

| Class | Status |
| --- | --- |
| `AuthenticationError` | 401 |
| `NotFoundError` | 404 |
| `RateLimitError` | 429. `code` is `quota_exceeded` when the monthly quota is used up |
| `EntrepriseError` | Any other failure, and the parent of all the above. `status` is `None` when `code` is `timeout` or `network_error` |

A malformed SIREN, SIRET or API key, an invalid `timeout` or `max_retries`, or a credential passed as a query parameter (`api_token`, `api_key`) raises `ValueError` before any request.

## Retries and timeouts

```python
EntrepriseClient(os.environ["ENTREPRISE_API_KEY"], timeout=10, max_retries=4)
```

- `429`, `502`, `503` and `504` are retried twice by default, with jittered exponential backoff on top of `Retry-After`.
- A `Retry-After` above 30 seconds is raised at once: the monthly quota is used up.
- `batch_companies`, `create_webhook`, `create_watch`, `watch_companies_bulk` and `create_alert` are only retried on `429`, so a gateway error never causes a duplicate charge or write.
- `timeout` (30 seconds by default) applies to each network operation, so a long export is fine while data keeps coming.
- Timeouts, network failures and interrupted exports raise. They are never retried silently.

## Types

Responses are plain dictionaries described by `TypedDict` classes in `entreprise_dev.types`.

## Contributing

`uv run pytest` runs the tests, `uv run pyright` checks the types. Report problems on [GitHub](https://github.com/entreprise-dev/sdks/issues).

## License

[MIT](https://github.com/entreprise-dev/sdks/blob/main/sdks/python/LICENSE)
