# Entreprise.dev TypeScript SDK

The official TypeScript SDK for [Entreprise.dev](https://entreprise.dev), the French company data API: SIRENE, INPI, BODACC and court decisions behind one key.

- **Zero dependencies.** Native `fetch`: Node 18+ and any runtime that has it.
- **Typed end to end.** Filters, responses and errors.
- **Safe by default.** Timeouts, bounded retries, no duplicate writes, no API key in errors.

## Install

```bash
npm install @entreprise-dev/sdk
```

## Quickstart

Create a key in the [dashboard](https://entreprise.dev/dashboard/cles), then:

```ts
import { EntrepriseClient } from "@entreprise-dev/sdk";

const client = new EntrepriseClient({ apiKey: process.env.ENTREPRISE_API_KEY! });

const { data: company } = await client.getCompany("780129987");
console.log(company.denomination); // RENAULT SAS
```

Keep the key on your server: never ship it in a browser bundle or a mobile app.

## Migrate from Pappers

Change the base URL and the key. Core endpoints, paths and response schemas match. Pappers-only filters we cannot apply, such as `region` or `capital_min`, return an explicit `400` error instead of being silently ignored: see [Pappers compatibility](https://entreprise.dev/docs/pappers) and the [migration guide](https://entreprise.dev/migration.md).

```diff
- const BASE_URL = "https://api.pappers.fr/v2";
+ const BASE_URL = "https://compat.entreprise.dev/v2";
```

Or use the typed client:

```ts
import { PappersClient } from "@entreprise-dev/sdk";

const pappers = new PappersClient({ apiKey: process.env.ENTREPRISE_API_KEY! });

const entreprise = await pappers.entreprise({ siren: "780129987" });
const results = await pappers.recherche({ q: "renault", par_page: 10 });
const statuts = await pappers.documentStatuts("780129987"); // Uint8Array
```

Beneficial owners are not served. Entreprise.dev is independent and not affiliated with Pappers.

## Usage

### Signals

Health, public ratios, governance, workforce and compliance, computed for you.

```ts
const { data: signals } = await client.getCompanySignals("780129987");
console.log(signals.health.status, signals.financials.net_margin_pct);
```

`null` always means unknown, never zero or false.

### Batch

Up to 100 companies per call. Companies that are not found are omitted.

```ts
const { data: companies } = await client.batchCompanies(["780129987", "552081317"]);
```

### Search

Filters work with or without `q`. Follow `next_cursor` for the next page.

```ts
const filters = { naf: ["62.01Z"], departments: ["75", "92"], creation_year_min: 2020 };

let page = await client.search({ ...filters, per_page: 100, facets: true });
console.log(page.total, page.facets?.departments);
while (page.next_cursor) {
  page = await client.search({ ...filters, per_page: 100, cursor: page.next_cursor });
}
```

### Prospection

Streams active legal entities without a known opt-out, one row at a time. Needs the `exports:read` scope.

```ts
for await (const lead of client.streamOutreachExport({ ...filters, max_rows: 500 })) {
  console.log(lead.siren, lead.company_name);
}
```

You remain responsible for informing contacts and honouring objections (GDPR). `streamProspectionExport` returns every match, without that filtering. An export stops at your remaining monthly row quota: compare the rows received with `search().total`.

### Documents

```ts
import { writeFile } from "node:fs/promises";

const { data: documents } = await client.getDocuments("780129987");
for (const { id, download_token } of documents) {
  if (download_token) await writeFile(`${id}.pdf`, await client.downloadDocument(download_token));
}
await writeFile("fiche.pdf", await client.downloadFichePdf("780129987"));
```

### Webhooks

```ts
const { data: webhook } = await client.createWebhook({
  url: "https://example.com/webhooks/entreprise",
  event_types: ["company.collective_procedure", "company.director_changed"],
});
await client.createWatch({ siren: "780129987", webhook_id: webhook.id });
```

Store `webhook.signing_secret`: it is returned once. Then [verify every signature](https://entreprise.dev/webhooks.md).

### Alerts

Follow a market instead of a list of companies. Filters are cumulative.

```ts
const { data: alert } = await client.createAlert({
  name: "Insolvencies in Paris restaurants",
  event_types: ["procedure_collective"],
  naf_prefixes: ["56.10A"],
  departements: ["75"],
  channel_type: "email", // or "webhook" with webhook_id
  email_to: "alerts@example.com",
});
const { data: deliveries } = await client.listAlertDeliveries(alert.id);
```

Watch up to 100 known companies in one call:

```ts
const { data } = await client.watchCompaniesBulk({ sirens: ["780129987", "552081317"], email_to: "alerts@example.com" });
console.log(data.added, data.skipped, data.invalid);
```

### Everything else

| Method | Returns |
| --- | --- |
| `getCompany(siren, { live: true })` | Profile enriched from the official registers |
| `getEstablishment(siret)` | One establishment |
| `getDirectors`, `getFinancials`, `getBodacc` | One section of the profile |
| `getCourtDecisions(siren, { page, page_size })` | Judilibre decisions, `page` starts at 0 |
| `downloadAvisSirenePdf(siren)` | SIRENE status notice |
| `listWebhooks`, `deleteWebhook`, `listWatches`, `deleteWatch`, `listAlerts`, `deleteAlert` | Monitoring |
| `accountUsage()` | Credits and exported rows this month |

## Errors

```ts
import { EntrepriseError, NotFoundError, RateLimitError } from "@entreprise-dev/sdk";

try {
  await client.getCompany("780129987");
} catch (error) {
  if (error instanceof NotFoundError) console.log("Unknown or non-diffusible company");
  else if (error instanceof RateLimitError) console.log(`Retry in ${error.retryAfter} s`);
  else if (error instanceof EntrepriseError) console.error(error.code, error.requestId);
  else throw error;
}
```

| Class | Status |
| --- | --- |
| `AuthenticationError` | 401 |
| `NotFoundError` | 404 |
| `RateLimitError` | 429. `code` is `quota_exceeded` when the monthly quota is used up |
| `EntrepriseError` | Any other failure, and the parent of all the above. `status` is `0` when `code` is `timeout` or `network_error` |

A malformed SIREN, SIRET or API key, an invalid `timeoutMs` or `maxRetries`, or a credential passed as a query parameter (`api_token`, `api_key`) throws a `TypeError` before any request.

## Retries and timeouts

```ts
new EntrepriseClient({ apiKey: process.env.ENTREPRISE_API_KEY!, timeoutMs: 10_000, maxRetries: 4 });
```

- `429`, `502`, `503` and `504` are retried twice by default, with jittered exponential backoff on top of `Retry-After`.
- A `Retry-After` above 30 seconds is raised at once: the monthly quota is used up.
- `batchCompanies`, `createWebhook`, `createWatch`, `watchCompaniesBulk` and `createAlert` are only retried on `429`, so a gateway error never causes a duplicate charge or write.
- `timeoutMs` (30 000 by default) bounds the wait for headers, then for the body, or for each chunk of an export.
- Timeouts, network failures and interrupted exports throw. They are never retried silently.

## Types

Every request and response type is exported:

```ts
import type { CompanyProfile, CompanySignals, SearchParams } from "@entreprise-dev/sdk";
```

The package is ESM only.

## Contributing

`npm ci && npm test` needs Node 22.6 or later. Report problems on [GitHub](https://github.com/entreprise-dev/sdks/issues).

## License

[MIT](LICENSE)
