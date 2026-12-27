# Entreprise.dev TypeScript SDK

The official TypeScript SDK for [Entreprise.dev](https://entreprise.dev), the French company data API: SIRENE, INPI, BODACC and court decisions behind one key.

No dependencies: it uses native `fetch` on Node 20+, Bun and Deno. Filters, responses and errors are typed.

## Install

```bash
pnpm add @entreprise-dev/sdk
npm install @entreprise-dev/sdk
bun add @entreprise-dev/sdk
deno add npm:@entreprise-dev/sdk
```

## Quickstart

Create a key in the [dashboard](https://entreprise.dev/dashboard/cles), export it as `ENTREPRISE_API_KEY`, then:

```ts
import { EntrepriseClient } from "@entreprise-dev/sdk";

const client = new EntrepriseClient({ apiKey: process.env.ENTREPRISE_API_KEY! });

const { data: company } = await client.getCompany("780129987");
console.log(company.denomination); // RENAULT SAS
```

Keep the key on your server: never ship it in a browser bundle or a mobile app.

## Migrate from Pappers

Change the base URL and the key. Core endpoints, paths and response schemas match. Filters we cannot apply, such as `capital_min`, return `400`: see [Pappers compatibility](https://entreprise.dev/docs/migration) and the [migration guide](https://entreprise.dev/migration.md).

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

Health, public ratios, governance, workforce and compliance in one call.

```ts
const { data: signals } = await client.getCompanySignals("780129987");
console.log(signals.health.status, signals.financials.net_margin_pct);
```

`null` always means unknown, never zero or false. `director_sanction_hits` lists directors who may match the DG Trésor asset freeze register, with a `confidence` of `exact_name_and_birth_month` or `name_homonym_warning`. A hit is never a verdict: verify the identity. The key is absent when no check was made.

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
const leads = client.streamOutreachExport({ ...filters, max_rows: 500 });
for await (const lead of leads) {
  console.log(lead.siren, lead.company_name);
}
if (leads.truncated) console.log("More companies match than were exported");
```

You remain responsible for informing contacts and honouring objections (GDPR). `streamProspectionExport` returns every match, without that filtering. An export stops at `max_rows` or at your remaining monthly row quota: `truncated` is then `true`. It is `undefined` until the first row is requested.

### Documents

```ts
import { writeFile } from "node:fs/promises";

const { data: documents } = await client.getDocuments("780129987");
for (const { id, download_token } of documents) {
  if (download_token) await writeFile(`${id}.pdf`, await client.downloadDocument(download_token));
}
await writeFile("fiche.pdf", await client.downloadFichePdf("780129987"));
```

### Open datasets

Served from local copies, 1 credit per page. Paginated sections hold `total` and `items`; page with `page` (1 to 10,000) and `per_page` (1 to 100, default 20).

Three sections are plain arrays, repeated on every page: `exceptions` (group), `conventions_collectives` (compliance), and `predecesseurs` and `successeurs` inside `siege` (history), where each chain stops at 50 links.

`meta.source` names the local register that answered, or `unavailable` when it is not loaded. An empty list is never proof of absence.

```ts
const { data } = await client.getContracts("780129987");
console.log(data.titulaire.total, data.titulaire.items[0]?.acheteur?.nom);
```

| Method | Returns |
| --- | --- |
| `getProperties(siren)` | Land parcels and premises owned by the company (DGFiP) |
| `getContracts(siren)` | Public contracts won or awarded (DECP) |
| `getHistory(siren)` | Past SIRENE values and establishment successions |
| `getGroup(siren)` | Parents and consolidated subsidiaries (GLEIF level 2) |
| `getCompliance(siren)` | Annuaire flags, FINESS, HATVP, CNIL DPO, JADE, KALI and AMF/ACPR blacklist |
| `getIp(siren)` | INPI trademarks, patents and designs |

`getIp` also returns `coverage` and `as_of`, each with `marques`, `brevets` and `dessins`. `coverage` is `loaded` (every title known to INPI, possibly none), `partial` (some may be missing) or `unavailable`. `as_of` is the date each kind was last read from its source, or `null`. Both keys can be absent.

### Annual accounts and associations

```ts
const { data: filings } = await client.getCompanyAnnualAccounts("780129987");
console.log(filings[0]?.date_cloture, filings[0]?.pages.length);

const { data: associations } = await client.searchAssociations({ q: "escalade", departement: "75" });
const { data: association } = await client.getAssociation("W751234567");
```

| Method | Returns |
| --- | --- |
| `getCompanyAnnualAccounts(siren)` | Annual accounts filed with the INPI, line by line. A confidential filing is listed without its figures |
| `getAssociation(id)` | One association of the RNA register, by RNA number (`W` and 9 characters) |
| `searchAssociations({ q, departement, active_only, page, per_page })` | Active associations by name or purpose, unless `active_only` is false |

Each call costs 1 credit. For the association of a SIREN, use `PappersClient.association`. As with the open datasets, `meta.source` is `unavailable` when the register is not loaded.

### Webhooks

```ts
const { data: webhook } = await client.createWebhook({
  url: "https://example.com/webhooks/entreprise",
  event_types: ["company.collective_procedure", "company.director_changed"],
});
await client.createWatch({ siren: "780129987", webhook_id: webhook.id });
```

Store `webhook.signing_secret`: it is returned once. Verify each delivery on the raw body, before parsing the JSON:

```ts
import { verifyWebhookSignature } from "@entreprise-dev/sdk";

export async function POST(request: Request): Promise<Response> {
  const rawBody = await request.text();
  const header = request.headers.get("x-entreprise-signature");
  if (!verifyWebhookSignature(rawBody, header, process.env.ENTREPRISE_WEBHOOK_SECRET!)) {
    return new Response(null, { status: 400 });
  }
  const event = JSON.parse(rawBody);
  return new Response(null, { status: 204 });
}
```

Pass the full secret, `whsec_` included. A malformed header, a wrong signature or a timestamp more than 300 seconds away returns `false`: change that limit with `{ toleranceSeconds }`. A delivery can arrive twice: ignore an `x-entreprise-delivery` already handled. See the [webhook reference](https://entreprise.dev/webhooks.md).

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

```ts
const { data: alert } = await client.createAlert({
  name: "Insolvencies in Paris restaurants",
  event_types: ["procedure_collective"],
  naf_prefixes: ["56.10A"],
  departements: ["75"],
  channel_type: "email", // or "webhook" with webhook_id
  email_to: process.env.ENTREPRISE_ACCOUNT_EMAIL!,
});
const { data: deliveries } = await client.listAlertDeliveries(alert.id);
```

`email_to` must be the email address of your account.

Watch up to 100 known companies in one call:

```ts
const { data } = await client.watchCompaniesBulk({ sirens: ["780129987", "552081317"], email_to: process.env.ENTREPRISE_ACCOUNT_EMAIL! });
console.log(data.added, data.skipped, data.invalid);
```

### Everything else

| Method | Returns |
| --- | --- |
| `getCompany(siren, { live: true })` | Profile enriched from the official registers |
| `getEstablishment(siret)` | One establishment |
| `establishments(siren, { page, per_page })` | Every establishment, open or closed, head office first: `siren`, `total` and `etablissements`. 1 credit per page |
| `getDirectors`, `getFinancials` | One section of the profile |
| `getBodacc(siren, { limit, cursor, famille, date_min, date_max })` | BODACC notices, newest first. Pass `meta.next_cursor` as `cursor` for the next page |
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

- `429` is retried twice by default, with jittered exponential backoff on top of `Retry-After`.
- A `Retry-After` above 30 seconds is raised at once: the monthly quota is used up.
- Every call that can cost a credit, every creation and every deletion is sent again only on `429`. A `502`, `503` or `504` is raised at once, so the SDK never causes a duplicate charge or write. Free lists and `accountUsage` are also retried on those three.
- `timeoutMs` (30 000 by default) bounds the wait for headers, then for the body, or for each chunk of an export.
- Timeouts, network failures and interrupted exports throw. They are not retried.

## Types

Every request and response type is exported:

```ts
import type { CompanyProfile, CompanySignals, SearchParams } from "@entreprise-dev/sdk";
```

The package is ESM only. `require()` also works on Node versions that can load ES modules (20.19, 22.12 and later).

## Contributing

`npm ci && npm test` needs Node 22.6 or later. Report problems on [GitHub](https://github.com/entreprise-dev/sdks/issues).

## License

[MIT](LICENSE)
