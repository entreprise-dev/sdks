---
name: entreprise-dev
description: Integrate French company data with the entreprise.dev API, MCP server and SDKs. Use when code or a question involves a SIREN or SIRET lookup (fiche entreprise, Kbis-like data, SIRENE), migrating from the Pappers API (api.pappers.fr), INPI filings (actes, statuts, comptes annuels, financials, PDFs), BODACC notices and procedures collectives, Judilibre court decisions, French B2B prospection lists (NAF, département, effectif), or webhooks on company changes.
---

# entreprise.dev

French company data: SIRENE (INSEE), RNE (INPI), BODACC, Judilibre. Base URL `https://api.entreprise.dev`; Pappers v2 compatible bridge: `https://compat.entreprise.dev/v2` (independent service, not affiliated with Pappers). OpenAPI: `https://entreprise.dev/openapi.json`. Docs index: `https://entreprise.dev/llms.txt`.

## Setup

The user creates a key at `https://entreprise.dev/dashboard/cles` (shown once). Read it from `ENTREPRISE_API_KEY`; never print, hardcode or commit it. New keys get `companies:read` and `search:read`; `exports:read` must be requested.

**MCP** in Claude Code (server and skill; the key is read from the environment at runtime):

```bash
claude plugin marketplace add entreprise-dev/sdks && claude plugin install entreprise-dev@entreprise-dev
```

Or in `.mcp.json`, keeping the `${ENTREPRISE_API_KEY}` placeholder literal. Never let a shell expand the key into a command:

```json
{
  "mcpServers": {
    "entreprise": {
      "type": "http",
      "url": "https://api.entreprise.dev/mcp",
      "headers": { "Authorization": "Bearer ${ENTREPRISE_API_KEY}" }
    }
  }
}
```

Cursor, Codex, Antigravity: `https://entreprise.dev/mcp.md`. Tools: `search_companies`, `get_company`, `get_company_signals`, `prospect_companies`, `get_company_documents`, `get_company_annual_accounts`, `get_association`, `search_associations`, `create_alert`, `watch_companies_bulk`, and one per other `/v1` company, watch, alert, webhook and usage route (33 tools in all). Arguments are type-checked: a SIREN sent as a number is refused with `-32602`.

**TypeScript** `@entreprise-dev/sdk` (Node 20+, Bun, Deno) and **Python** `entreprise-dev` (3.10+, imported as `entreprise_dev`). Use the package manager of the project; for Python, default to `uv` and run scripts with `uv run python app.py`:

```bash
pnpm add @entreprise-dev/sdk   # or npm install, bun add
uv add entreprise-dev          # or uv pip install entreprise-dev, outside a project
```

```ts
import { EntrepriseClient } from "@entreprise-dev/sdk";
const client = new EntrepriseClient({ apiKey: process.env.ENTREPRISE_API_KEY! });
const { data } = await client.getCompanySignals("780129987");
```

```python
import os
from entreprise_dev import EntrepriseClient

with EntrepriseClient(os.environ["ENTREPRISE_API_KEY"]) as client:
    signals = client.get_company_signals("780129987")["data"]
```

Source: `https://github.com/entreprise-dev/sdks`. No SDK for the language: call the HTTP API directly.

## Which API

| Situation | Use |
| --- | --- |
| Code already calls `api.pappers.fr` | replace the base URL with `https://compat.entreprise.dev/v2` and change the key; keep the parsing, check the filters |
| New code | `/v1/*` |
| Risk score, health, ratios | `/v1/companies/{siren}/signals` |
| Litigation | `/v1/companies/{siren}/court-decisions` |
| Detailed balance sheet and income statement lines | `/v1/companies/{siren}/accounts` |
| Associations (RNA number, name or purpose) | `/v1/associations/{rna}`, `/v1/associations/search` |
| Asset freeze screening of names or SIRENs | `POST /v1/sanctions/screen`, with a key granted `sanctions:screen` |
| Many known SIRENs | `POST /v1/companies/batch` |
| Lead list or full extraction | `/v1/prospection/export` |
| React to changes of known companies | `/v1/watches` (`/v1/watches/bulk` for up to 100), by webhook or email, never polling |
| Follow a market (new companies, insolvencies in a sector or area) | `/v1/alerts` |
| Interactive question in an agent | MCP tools |

`PappersClient` exists in both SDKs for the bridge. `/v2` returns 404 on `api.entreprise.dev`; never send it there. `/v2` paths below are relative to `https://compat.entreprise.dev`.

Core endpoints, paths and response schemas match. Filters we cannot apply, such as `effectif_min` or `capital_min`, return `400`: remove them or use a supported filter (`tranche_effectif_min` for the headcount, `region` for INSEE region codes). Details: `https://entreprise.dev/docs/migration`, `https://entreprise.dev/migration.md`.

## Endpoints

Lookups, searches and PDFs are charged on success only: an error costs 0.

| Endpoint | Scope | Credits |
| --- | --- | --- |
| `GET /v1/companies/{siren}` (`?live=true` adds directors, accounts, filings) | `companies:read` | 1 |
| `GET /v1/companies/{siren}/directors`, `/financials`, `/documents` | `companies:read` | 1 |
| `GET /v1/companies/{siren}/bodacc?limit=100&cursor=&famille=&date_min=&date_max=` | `companies:read` | 1 per page |
| `GET /v1/companies/{siren}/signals` | `companies:read` | 1 |
| `GET /v1/companies/{siren}/court-decisions?page=0&page_size=10` | `companies:read` | 1 |
| `GET /v1/companies/{siren}/properties`, `/contracts`, `/history`, `/group`, `/compliance`, `/ip` (`?page=1&per_page=20`) | `companies:read` | 1 per page |
| `GET /v1/companies/{siren}/fiche.pdf`, `/avis-sirene.pdf` | `companies:read` | 1 |
| `GET /v1/documents/download?token=` | `companies:read` | 1, then 0 for the same filing within 15 min |
| `POST /v1/companies/batch` `{"sirens": [...]}` (1 to 100) | `companies:read` | 1 per company found |
| `POST /v1/sanctions/screen` `{"items": [...]}` (1 to 500) | `sanctions:screen`, granted by our team only | 1 per call |
| `GET /v1/companies/{siren}/accounts` | `companies:read` | 1 |
| `GET /v1/associations/{rna}` | `companies:read` | 1 |
| `GET /v1/associations/search?q=&departement=&active_only=&page=&per_page=` | `search:read` | 1 per page |
| `GET /v1/companies/{siren}/establishments` | `companies:read` | 1 per page |
| `GET /v1/establishments/{siret}` | `companies:read` | 1 |
| `GET` or `POST /v1/search` | `search:read` | 1 per page |
| `GET` or `POST /v1/prospection/export` | `exports:read` | 1 per 100 rows started, plus the monthly row quota |
| `GET /v1/account/usage` | any key | 0 |
| `GET`, `POST /v1/webhooks`, `DELETE /v1/webhooks/{id}` | any key, `POST` on a paid plan | 0 |
| `GET`, `POST /v1/watches`, `DELETE /v1/watches/{siren}` | any key, by email only on Free (max 3) | 0 |
| `POST /v1/watches/bulk` `{"sirens": [...]}` (1 to 100) | any key, by email only on Free (max 3) | 0 |
| `GET`, `POST /v1/alerts`, `DELETE /v1/alerts/{id}`, `GET /v1/alerts/{id}/deliveries` | any key, 1 email alert on Free | 0 |
| Each webhook or email delivery, retries included | none | 0 |
| `POST /mcp` `tools/call` | per tool | as the `/v1` route |
| `GET /v2/entreprise`, `/v2/entreprise/comptes`, `/v2/association`, `/v2/document/*` | `companies:read` | same as `/v1` |
| `GET /v2/recherche`, `/v2/recherche-dirigeants`, `/v2/recherche-publications`, `/v2/recherche-documents` | `search:read` | 1 per page |
| `GET /v2/suggestions` | `search:read` | 0 |
| `GET /v2/suivi-jetons` | any key | 0 |

Sections of `/properties`, `/contracts`, `/history`, `/group`, `/compliance` and `/ip` hold `{total, items}`, with `page` up to 10 000 and `per_page` up to 100. Plain arrays instead: `group.exceptions`, `compliance.conventions_collectives`, and the two chains of `history.siege` (50 links at most each). An empty list is not proof of absence: `meta.source` is `unavailable` when the register is not loaded.

`/ip` also gives `coverage` and `as_of` for `marques`, `brevets` and `dessins`. `loaded`: every title was read, possibly none. `partial`: the company is not synced yet, or holds more titles than INPI lets one read; when the sync queue is enabled, a legal entity not synced yet is queued by this first call, so read it again later. `unavailable`: no register loaded. Some patents state years only as strings, in `annee_publication` and `annee_delivrance`, and have no title.

`/signals` carries `court_decisions` (`total`, `latest_decision_date`) when our Judilibre mirror is complete. Absent means unknown, never zero.

`/v1/sanctions/screen` items are `{"kind": "entity", "siren"?, "name"?}` (one of the two at least) or `{"kind": "person", "nom", "prenom", "birth_month"?}` (`YYYY-MM`), each with an optional `id` echoed back. Nothing is stored or logged. A name match (`is_candidate: true`, `name_homonym_warning`) is a lead for a human, never a verdict. `503` means the register is missing: never read it as "no match".

BODACC history is complete and newest first. `limit` is 500 at most; `famille` is one of `collective`, `conciliation`, `creation`, `divers`, `dpc`, `immatriculation`, `modification`, `radiation`, `retablissement_professionnel`, `vente`; while `meta.truncated` is `true`, pass `meta.next_cursor` back as `cursor` with the same filters. `depot.date_cloture` is an ISO date and `depot.confidentiel` flags confidential accounts. Skip notices that carry `annule_par`: a later notice cancels them.

`/v1` answers `{data, meta}`, except `/v1/search`: `{total, page, per_page, next_cursor, sirens, cards, facets}`.

Search filters: `q` (optional), `search_mode` (`exact|prefix|typo|auto`), `naf` (NAF rev. 2 or NAF 2025 code or prefix: `62.01Z`, `62`), `naf25` (NAF 2025 only), `departments`, `postal_codes`, `communes`, `employee_bands` (INSEE codes: `11` = 10 to 19 employees), `legal_categories` (`5710` = SAS), `status` (`A|C`), `legal_entities_only`, `creation_year_min`, `creation_year_max`, `ess`, `mission`, `employer`, `hq_employer`, `facets`, `include_cards`, `page`, `per_page` (max 100), `cursor`. Exports also take `format` (`ndjson|csv|outreach_jsonl`) and `max_rows`. Lists are comma-separated in a query string, arrays in JSON. An unknown filter returns 400.

SDK 0.1.3 covers accounts, associations and establishments: `getCompanyAnnualAccounts`, `getAssociation`, `searchAssociations`, `getEstablishment` (snake_case in Python). Call `/establishments` (the paginated list) and `/v1/sanctions/screen` over HTTP. An RNA number is `W`, a 2-character department code (`75`, `2A`, `9R`) and 7 digits. A confidential filing is listed without its figures.

## Local enrichment sources

Compiled from official open data, so reading them does not depend on a live register. Check `/openapi.json` for the fields exposed today, and never infer a missing one.

| Data | Source | Reading it |
| --- | --- | --- |
| IDCC (collective agreements) | Ministry of Labour | A company can have several |
| TVA (VAT number) | DGFiP | Active numbers |
| LEI | GLEIF | Comes with its registration status |
| RGE | ADEME | Certified renovation company |
| Qualiopi | Public list of training bodies | Certified training body |
| Egapro | Ministry of Labour | Gender equality score and its year |
| Bio | Agence Bio | Organic operator |
| EPV | Entreprises du Patrimoine Vivant | Heritage label |
| Gel des avoirs (asset freezes) | DG Trésor | A match by name is a lead to review, never a verdict |

## Alerts and watches

A watch follows one company; an alert follows every company matching its filters. A watch takes `webhook_id`, `email_to` (the account address only) or both, and defaults to the first active webhook. The bulk route answers `{added, skipped, invalid}`; `skipped` means already watched or unknown.

`POST /v1/alerts`:

```json
{
  "name": "Insolvencies in Paris restaurants",
  "event_types": ["procedure_collective"],
  "naf_prefixes": ["56.10A"],
  "departements": ["75"],
  "channel_type": "email"
}
```

- `event_types`: `creation`, `procedure_collective`, `cession_fonds`, `director_changed`, `status_changed`, `capital_changed`, `depot_comptes`, `registry_changed`.
- Filters are cumulative: `naf_prefixes` (max 20), `departements` (max 30), `capital_min_euros`. Without any, `"wildcard": true` is required.
- `channel_type`: `webhook` with `webhook_id` only (event `alert.matched`), or `email`, always sent to the account address: `email_to` is optional and any other address is refused. `frequency`: `realtime` (webhook default) or `daily` (email default).
- `alert.matched` data also describes the BODACC notice: `notice_status` (`published`, `corrected`, `cancelled`), `notice_id`, `related_notice_id` (the notice corrected or cancelled), `notice_url`, `notice_date`, `tribunal`, `notice_excerpt`, `modification_topics`, `deposit`. Absent when unknown.
- Watch webhook `event_types`: `company.ceased`, `company.collective_procedure`, `company.business_sale`, `company.accounts_deposited`, `company.registry_changed`, `company.notice_corrected`, `company.notice_cancelled`, `company.director_changed`, `company.financials_filed`, `company.document_filed`, `company.capital_changed`, `company.sanction_hit`, or `*` (default). BODACC events carry `notice_ids` and `notices`; `company.registry_changed` adds `changes` and `modification_topics`. An unknown name is accepted but never fires. `company.sanction_hit` exists for watches only, not as an alert trigger.

| Action | MCP tool | CLI |
| --- | --- | --- |
| Alerts | `list_alerts`, `create_alert`, `delete_alert`, `list_alert_deliveries` | `entreprise alerts list\|create\|delete\|deliveries` |
| Watches | `list_watches`, `watch_company`, `watch_companies_bulk`, `unwatch_company` | `entreprise watches list\|add\|bulk\|remove` |

The CLI reads `ENTREPRISE_API_KEY`: `entreprise alerts create --name "Paris" --event creation --dept 75 --email "$ACCOUNT_EMAIL"`, where `--email` is the account address. SDKs: `createAlert` / `create_alert`, `watchCompaniesBulk` / `watch_companies_bulk`.

## Plans and limits

| Plan | Price, excl. VAT | Credits / month | Exported rows / month | Rate per key | Alerts | Watches |
| --- | --- | --- | --- | --- | --- | --- |
| Free | 0 € | 500 | 25 | 120 / min | 1 (email only) | 3 (email only) |
| Starter | 19 € | 15 000 | 5 000 | 600 / min | 3 | 50 |
| Pro | 79 € | 100 000 | 50 000 | 1 800 / min | 25 | 500 |
| Scale | 299 € | 1 000 000 | 500 000 | 6 000 / min | 200 | 5 000 |

No overage billing: an exhausted quota answers 429 until the 1st of next month (UTC). Current grid: `https://entreprise.dev/pricing.md`.

## Rules

1. **Batch, do not loop.** Send up to 100 SIRENs to `POST /v1/companies/batch` instead of N calls. It reads the corpus and cache only, without live enrichment, and silently omits companies not found: diff the result against the request.
2. **Paginate with cursors.** Pass `next_cursor` back as `cursor`, with the same filters. `/v2/recherche` refuses anything past 400 results: start with `curseur=*`, then follow `curseurSuivant`. For a full list, stream the export (100 000 rows max; `x-entreprise-truncated: true` means rows are missing).
3. **Verify webhooks.** Header `x-entreprise-signature: t=<unix>,v1=<hex>` is the HMAC-SHA256 of `<t>.<raw body>` keyed with the full `signing_secret`, prefix included. Use the raw bytes, a constant-time comparison and a timestamp tolerance; deduplicate on `x-entreprise-delivery`. Code: `https://entreprise.dev/webhooks.md`.
4. **Expect partially diffusible companies.** INSEE status `P` appears as `diffusable: false` (`/v2/entreprise`), `diffusion_status: "P"` (`/v1`) or `is_diffusible: false` (signals), with a null name and VAT number and a redacted address. Show "non diffusible"; never rebuild the identity from another source. Without `live=true`, or in a batch, such a company may simply be absent.
5. **Never request beneficial owners (RBE).** `/v2/document/beneficiaires-effectifs` and `/v2/document/declaration_beneficiaires_effectifs` always return 403 (CJEU ruling, 22 November 2022), and `beneficiaires_effectifs` is always `[]`. Do not retry, and do not infer owners from directors.
6. **Respect opt-outs before B2B prospection.** Use `format=outreach_jsonl` or the `prospect_companies` tool: active, diffusible legal entities only, without known opt-outs or non-employer property SCIs. With any other source, exclude `compliance.commercial_opt_out: true` (`/v2`: `opposition_utilisation_commerciale`) and treat `null` as unknown. The user must still inform contacts of the data source, offer an opt-out in every message and honour objections (GDPR, CNIL).
7. **Keep the key server-side.** Never put it in a browser bundle, a mobile app or a `NEXT_PUBLIC_*` or `VITE_*` variable. Proxy through a backend.
8. **Read `null` as unknown**, not zero or false. `financials.accounts_confidential: true` means the latest accounts are not public. `meta.partial: true` means a live source did not answer.
9. **Keep SIREN (9 digits) and SIRET (14) as strings**: they can start with zero.

## Errors

`/v1`: `{"error": {"code", "message", "request_id"}}`. `/v2`: `{"statusCode", "error", "message"}`.

| Status | Meaning | Action |
| --- | --- | --- |
| 400 `bad_request` | Invalid identifier or filter | Fix the request |
| 401 `unauthorized` | Missing or invalid key | Check `ENTREPRISE_API_KEY` |
| 403 `forbidden` | Missing scope, free plan (webhooks or plan limit), or RBE | Change the key or plan, or drop the call |
| 404 `not_found` | Absent, non-diffusible or opposed company | Treat as final |
| 429 `rate_limit_exceeded` | Too fast | Wait `Retry-After` (1 s) |
| 429 `quota_exceeded` | Monthly quota used up | Stop; `Retry-After` runs to the 1st of next month |
| 500 `internal_error` | Failure on our side | Report it with `request_id` |
| 502 `upstream_error`, 503 `service_unavailable` | Official source down or not configured | Retry with backoff, then report |

The SDKs already retry 429: do not add a second retry loop. Free lists and usage are also retried on 502, 503 and 504. Calls that can cost a credit, creations and deletions are not, since a gateway error may hide a charge or a write that succeeded.
