# Entreprise.dev Python SDK

The official Python SDK for [Entreprise.dev](https://entreprise.dev), the French company data API: SIRENE, INPI, BODACC and court decisions behind one key.

Sync and async clients share the same methods, built on `httpx`. Filters, responses and errors are typed. Requires Python 3.10 or later.

## Install

```bash
uv add entreprise-dev
```

Or in an existing environment:

```bash
uv pip install entreprise-dev
```

## Quickstart

Create a key in the [dashboard](https://entreprise.dev/dashboard/cles) and export it as `ENTREPRISE_API_KEY`. Save this as `quickstart.py`:

```python
import os
from entreprise_dev import EntrepriseClient

client = EntrepriseClient(os.environ["ENTREPRISE_API_KEY"])

company = client.get_company("780129987")["data"]
print(company.get("denomination"))  # RENAULT SAS
```

```bash
uv run python quickstart.py
```

Call `client.close()` when done, or let a context manager do it: `with EntrepriseClient(api_key) as client:`.

### Async

```python
import asyncio
import os
from entreprise_dev import AsyncEntrepriseClient


async def main() -> None:
    async with AsyncEntrepriseClient(os.environ["ENTREPRISE_API_KEY"]) as client:
        renault, edf = await asyncio.gather(client.get_company("780129987"), client.get_company("552081317"))
        async for lead in client.iter_outreach_export(departments=["75"], max_rows=100):
            print(lead["company_name"])


asyncio.run(main())
```

## Migrate from Pappers

Change the base URL and the key. Core endpoints, paths and response schemas match. Filters we cannot apply, such as `capital_min`, return `400`: see [Pappers compatibility](https://entreprise.dev/docs/migration) and the [migration guide](https://entreprise.dev/migration.md).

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

Health, public ratios, governance, workforce and compliance in one call.

```python
signals = client.get_company_signals("780129987")["data"]
print(signals["health"]["status"], signals["financials"]["net_margin_pct"])
```

`None` always means unknown, never zero or false. `director_sanction_hits` lists directors who may match the DG Trésor asset freeze register, with a `confidence` of `exact_name_and_birth_month` or `name_homonym_warning`. A hit is never a verdict: verify the identity. The key is absent when no check was made.

### Batch

Up to 100 companies per call. Companies that are not found are omitted.

```python
companies = client.batch_companies(["780129987", "552081317"])["data"]
```

### Search

Filters work with or without `q`. Follow `next_cursor` for the next page.

```python
from entreprise_dev import ProspectionFilters

filters: ProspectionFilters = {"naf": ["62.01Z"], "departments": ["75", "92"], "creation_year_min": 2020}

page = client.search(**filters, per_page=100, facets=True)
print(page["total"])
while cursor := page["next_cursor"]:
    page = client.search(**filters, per_page=100, cursor=cursor)
```

### Prospection

Streams active legal entities without a known opt-out, one row at a time. Needs the `exports:read` scope.

```python
leads = client.iter_outreach_export(**filters, max_rows=500)
for lead in leads:
    print(lead["siren"], lead["company_name"])
if leads.truncated:
    print("More companies match than were exported")
```

You remain responsible for informing contacts and honouring objections (GDPR). `iter_prospection_export` returns every match, without that filtering. An export stops at `max_rows` or at your remaining monthly row quota: `truncated` is then `True`. It is `None` until the first row is requested.

### Documents

```python
from pathlib import Path

for document in client.get_documents("780129987")["data"]:
    if token := document["download_token"]:
        Path(f"{document['id']}.pdf").write_bytes(client.download_document(token))

Path("fiche.pdf").write_bytes(client.download_fiche_pdf("780129987"))
```

### Open datasets

Served from local copies, 1 credit per page. Paginated sections hold `total` and `items`; page with `page` (1 to 10,000) and `per_page` (1 to 100, default 20).

Three sections are plain arrays, repeated on every page: `exceptions` (group), `conventions_collectives` (compliance), and `predecesseurs` and `successeurs` inside `siege` (history), where each chain stops at 50 links.

`meta.source` names the local register that answered, or `unavailable` when it is not loaded. An empty list is never proof of absence.

```python
won = client.get_contracts("780129987")["data"]["titulaire"]
print(won["total"], [contract.get("objet") for contract in won["items"]])
```

| Method | Returns |
| --- | --- |
| `get_properties(siren)` | Land parcels and premises owned by the company (DGFiP) |
| `get_contracts(siren)` | Public contracts won or awarded (DECP) |
| `get_history(siren)` | Past SIRENE values and establishment successions |
| `get_group(siren)` | Parents and consolidated subsidiaries (GLEIF level 2) |
| `get_compliance(siren)` | Annuaire flags, FINESS, HATVP, CNIL DPO, JADE, KALI and AMF/ACPR blacklist |
| `get_ip(siren)` | INPI trademarks, patents and designs |

`get_ip` also returns `coverage` and `as_of`, each with `marques`, `brevets` and `dessins`. `coverage` is `loaded` (every title known to INPI, possibly none), `partial` (some may be missing) or `unavailable`. `as_of` is the date each kind was last read from its source, or `None`. Both keys can be absent.

### Annual accounts and associations

```python
filings = client.get_company_annual_accounts("780129987")["data"]
for filing in filings:
    print(filing["date_cloture"], len(filing["pages"]))

associations = client.search_associations("escalade", departement="75")["data"]
association = client.get_association("W751234567")["data"]
```

| Method | Returns |
| --- | --- |
| `get_company_annual_accounts(siren)` | Annual accounts filed with the INPI, line by line. A confidential filing is listed without its figures |
| `get_association(id)` | One association of the RNA register, by RNA number (`W` and 9 characters) |
| `search_associations(q, departement=None, active_only=True, page=1, per_page=20)` | Active associations by name or purpose, unless `active_only` is false |

Each call costs 1 credit. For the association of a SIREN, use `PappersClient.association`. As with the open datasets, `meta.source` is `unavailable` when the register is not loaded.

### Webhooks

```python
webhook = client.create_webhook(
    "https://example.com/webhooks/entreprise",
    event_types=["company.collective_procedure", "company.director_changed"],
)["data"]
client.create_watch("780129987", webhook_id=webhook["id"])
```

Store `webhook["signing_secret"]`: it is returned once. Verify each delivery on the raw body, before parsing the JSON:

```python
from entreprise_dev import verify_webhook_signature


def is_authentic(raw_body: bytes, headers: dict[str, str]) -> bool:
    secret = os.environ["ENTREPRISE_WEBHOOK_SECRET"]
    return verify_webhook_signature(raw_body, headers.get("x-entreprise-signature"), secret)
```

Pass the full secret, `whsec_` included. A malformed header, a wrong signature or a timestamp more than 300 seconds away returns `False`: change that limit with `tolerance_seconds`. A delivery can arrive twice: ignore an `x-entreprise-delivery` already handled. See the [webhook reference](https://entreprise.dev/webhooks.md).

`WebhookEvent` lists every event. Notice events carry the BODACC notices in `data.notices`, with their status, court, excerpt and link:

| Event | Sent when |
| --- | --- |
| `company.ceased`, `company.director_changed`, `company.capital_changed` | The company closes, its directors or its capital change |
| `company.collective_procedure`, `company.business_sale`, `company.accounts_deposited` | BODACC publishes an insolvency, a business sale or an accounts filing |
| `company.registry_changed` | The name, legal form, head office or activity changes, or BODACC announces such a change |
| `company.notice_corrected`, `company.notice_cancelled` | BODACC corrects or cancels a notice, named in `related_notice_id` |
| `company.financials_filed`, `company.document_filed` | A later fiscal year or a public document is available |
| `company.sanction_hit` | The company or a public director newly matches the DG Trésor asset freeze register, to be verified |
| `alert.matched` | A saved alert matches, whatever `event_types` the webhook lists |

### Alerts

Follow a market instead of a list of companies. A company must match every filter, and you are notified of each match. Alerts and deliveries cost 0 credits. `event_types` accepts `creation`, `procedure_collective`, `cession_fonds`, `director_changed`, `status_changed`, `capital_changed`, `depot_comptes` and `registry_changed`.

```python
alert = client.create_alert(
    name="Insolvencies in Paris restaurants",
    event_types=["procedure_collective"],
    naf_prefixes=["56.10A"],
    departements=["75"],
    channel_type="email",  # or "webhook" with webhook_id
    email_to=os.environ["ENTREPRISE_ACCOUNT_EMAIL"],
)["data"]
deliveries = client.list_alert_deliveries(alert["id"])["data"]
```

`email_to` must be the email address of your account.

Watch up to 100 known companies in one call:

```python
result = client.watch_companies_bulk(["780129987", "552081317"], email_to=os.environ["ENTREPRISE_ACCOUNT_EMAIL"])["data"]
print(result["added"], result["skipped"], result["invalid"])
```

### Everything else

| Method | Returns |
| --- | --- |
| `get_company(siren, live=True)` | Profile enriched from the official registers |
| `get_establishment(siret)` | One establishment |
| `establishments(siren, page=1, per_page=20)` | Every establishment, open or closed, head office first: `siren`, `total` and `etablissements`. 1 credit per page |
| `get_directors`, `get_financials` | One section of the profile |
| `get_bodacc(siren, limit=100, cursor=None, famille=None, date_min=None, date_max=None)` | BODACC notices, newest first. Pass `meta.next_cursor` as `cursor` for the next page |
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

- `429` is retried twice by default, with jittered exponential backoff on top of `Retry-After`.
- A `Retry-After` above 30 seconds is raised at once: the monthly quota is used up.
- Every call that can cost a credit, every creation and every deletion is sent again only on `429`. A `502`, `503` or `504` is raised at once, so the SDK never causes a duplicate charge or write. Free lists and `account_usage` are also retried on those three.
- `timeout` (30 seconds by default) applies to each network operation, so a long export is fine while data keeps coming.
- Timeouts, network failures and interrupted exports raise. They are not retried.

## Types

Responses are plain dictionaries described by `TypedDict` classes, all importable from `entreprise_dev`. Read optional keys with `.get()`.

## Contributing

`uv run pytest` runs the tests, `uv run pyright` checks the types. Report problems on [GitHub](https://github.com/entreprise-dev/sdks/issues).

## License

[MIT](https://github.com/entreprise-dev/sdks/blob/main/sdks/python/LICENSE)
