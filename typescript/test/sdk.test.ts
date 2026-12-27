import assert from "node:assert/strict";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { test, type TestContext } from "node:test";
import { inspect } from "node:util";
import {
  AuthenticationError,
  EntrepriseClient,
  EntrepriseError,
  NotFoundError,
  PappersClient,
  RateLimitError,
  verifyWebhookSignature,
} from "../src/index.ts";
import type {
  EstablishmentsResponse,
  AnnualAccountsResponse,
  AssociationsResponse,
  CompanyProfile,
  CourtDecisionsResponse,
  AlertEventType,
  CreateAlertParams,
  WebhookEvent,
  ApiResponse,
  BodaccNotice,
  CompanyProperties,
  DatasetSection,
  LocalDataMeta,
  LocalDataResponse,
  LocalDataSource,
  CompanyContracts,
  ContractParty,
  DpoOrganisation,
  EstablishmentSuccession,
  HealthFacility,
  LinkedEstablishment,
  CompanyHistory,
  CompanyGroup,
  CompanyCompliance,
  CompanyIp,
  CompanySignals,
  DirectorSanctionHit,
  CourtDecisionsPage,
  PappersDirigeant,
  PappersPage,
  PappersPublication,
  PappersPublicationCompany,
} from "../src/index.ts";

type Reply = (response: ServerResponse, request: IncomingMessage) => void;
interface Recorded { method: string; url: string; headers: IncomingMessage["headers"]; body: string }

const json = (status: number, body: unknown, headers: Record<string, string> = {}): Reply => (response) => {
  response.writeHead(status, { "content-type": "application/json", ...headers }).end(JSON.stringify(body));
};
const v1Error = (status: number, code: string, headers = {}) =>
  json(status, { error: { code, message: `m:${code}`, request_id: "req_1" } }, headers);
const ok = json(200, { data: {}, meta: {} });

async function serve(t: TestContext, ...replies: Reply[]) {
  const requests: Recorded[] = [];
  const server = createServer(async (request, response) => {
    let body = "";
    for await (const chunk of request) body += chunk;
    requests.push({ method: request.method!, url: request.url!, headers: request.headers, body });
    replies[Math.min(requests.length, replies.length) - 1]!(response, request);
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => {
    server.closeAllConnections();
    server.close();
  });
  const origin = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  return {
    requests,
    v1: (options = {}) => new EntrepriseClient({ apiKey: "ent_test", baseUrl: `${origin}/v1/`, ...options }),
    v2: (options = {}) => new PappersClient({ apiKey: "ent_test", baseUrl: `${origin}/v2`, ...options }),
  };
}

async function failure(promise: Promise<unknown>): Promise<EntrepriseError> {
  const error = await promise.then(() => assert.fail("expected a rejection"), (reason: unknown) => reason);
  assert.ok(error instanceof EntrepriseError, String(error));
  return error;
}

// A record must name every member of the union, and nothing else.
const webhookEvents = Object.keys({
  "company.ceased": true,
  "company.collective_procedure": true,
  "company.business_sale": true,
  "company.accounts_deposited": true,
  "company.registry_changed": true,
  "company.notice_corrected": true,
  "company.notice_cancelled": true,
  "company.director_changed": true,
  "company.financials_filed": true,
  "company.document_filed": true,
  "company.capital_changed": true,
  "company.sanction_hit": true,
  "alert.matched": true,
} satisfies Record<WebhookEvent, true>) as WebhookEvent[];
const alertEvents = Object.keys({
  creation: true,
  procedure_collective: true,
  cession_fonds: true,
  director_changed: true,
  status_changed: true,
  capital_changed: true,
  depot_comptes: true,
  registry_changed: true,
} satisfies Record<AlertEventType, true>) as AlertEventType[];

const alertParams: CreateAlertParams = {
  name: "Insolvencies in Paris",
  event_types: alertEvents,
  departements: ["75"],
  channel_type: "email",
  email_to: "user@example.test",
};
const v1Routes: [string, (client: EntrepriseClient) => Promise<unknown>, string, unknown?][] = [
  ["getCompany", (c) => c.getCompany("780129987"), "GET /v1/companies/780129987"],
  ["getCompany live", (c) => c.getCompany("780129987", { live: true }), "GET /v1/companies/780129987?live=true"],
  ["getEstablishment", (c) => c.getEstablishment("78012998703591"), "GET /v1/establishments/78012998703591"],
  ["search", (c) => c.search({ q: "l'oréal & co" }), "GET /v1/search?q=l%27or%C3%A9al+%26+co"],
  [
    "search by filters only",
    (c) => c.search({ naf: ["62.01Z", "62.02A"], ess: false, facets: true, cursor: "a+b=" }),
    "GET /v1/search?naf=62.01Z%2C62.02A&ess=false&facets=true&cursor=a%2Bb%3D",
  ],
  ["batchCompanies", (c) => c.batchCompanies(["780129987"]), "POST /v1/companies/batch", { sirens: ["780129987"] }],
  ["getDirectors", (c) => c.getDirectors("780129987"), "GET /v1/companies/780129987/directors"],
  ["getFinancials", (c) => c.getFinancials("780129987"), "GET /v1/companies/780129987/financials"],
  ["establishments", (c) => c.establishments("780129987"), "GET /v1/companies/780129987/establishments"],
  [
    "establishments page",
    (c) => c.establishments("780129987", { page: 2, per_page: 50 }),
    "GET /v1/companies/780129987/establishments?page=2&per_page=50",
  ],
  ["getCompanyAnnualAccounts", (c) => c.getCompanyAnnualAccounts("780129987"), "GET /v1/companies/780129987/accounts"],
  ["getAssociation", (c) => c.getAssociation(" w2a1234567 "), "GET /v1/associations/W2A1234567"],
  ["searchAssociations", (c) => c.searchAssociations({ q: "a&b" }), "GET /v1/associations/search?q=a%26b"],
  [
    "searchAssociations filters",
    (c) => c.searchAssociations({ q: "judo", departement: "75", active_only: false, page: 2, per_page: 50 }),
    "GET /v1/associations/search?q=judo&departement=75&active_only=false&page=2&per_page=50",
  ],
  ["getBodacc", (c) => c.getBodacc("780129987"), "GET /v1/companies/780129987/bodacc"],
  [
    "getBodacc page",
    (c) => c.getBodacc("780129987", {
      limit: 500, cursor: "2026-11-10|A1", famille: "dpc", date_min: "2020-01-01", date_max: "2026-12-31",
    }),
    "GET /v1/companies/780129987/bodacc?limit=500&cursor=2026-11-10%7CA1&famille=dpc&date_min=2020-01-01&date_max=2026-12-31",
  ],
  ["getCompanySignals", (c) => c.getCompanySignals("780129987"), "GET /v1/companies/780129987/signals"],
  [
    "getCompanySignals offline",
    (c) => c.getCompanySignals("780129987", { live: false }),
    "GET /v1/companies/780129987/signals?live=false",
  ],
  ["getCourtDecisions", (c) => c.getCourtDecisions("780129987"), "GET /v1/companies/780129987/court-decisions"],
  [
    "getCourtDecisions page",
    (c) => c.getCourtDecisions("780129987", { page: 0, page_size: 50 }),
    "GET /v1/companies/780129987/court-decisions?page=0&page_size=50",
  ],
  ["getProperties", (c) => c.getProperties("780129987"), "GET /v1/companies/780129987/properties"],
  ["getContracts", (c) => c.getContracts("780129987"), "GET /v1/companies/780129987/contracts"],
  ["getHistory", (c) => c.getHistory("780129987"), "GET /v1/companies/780129987/history"],
  ["getGroup", (c) => c.getGroup("780129987"), "GET /v1/companies/780129987/group"],
  ["getCompliance", (c) => c.getCompliance("780129987"), "GET /v1/companies/780129987/compliance"],
  ["getIp", (c) => c.getIp("780129987", { page: 2, per_page: 50 }), "GET /v1/companies/780129987/ip?page=2&per_page=50"],
  ["getDocuments", (c) => c.getDocuments("780129987"), "GET /v1/companies/780129987/documents"],
  ["listWebhooks", (c) => c.listWebhooks(), "GET /v1/webhooks"],
  ["createWebhook", (c) => c.createWebhook({ url: "https://a.test" }), "POST /v1/webhooks", { url: "https://a.test" }],
  [
    "createWebhook events",
    (c) => c.createWebhook({ url: "https://a.test", event_types: webhookEvents }),
    "POST /v1/webhooks",
    { url: "https://a.test", event_types: webhookEvents },
  ],
  ["deleteWebhook", (c) => c.deleteWebhook("../api-keys/1"), "DELETE /v1/webhooks/..%2Fapi-keys%2F1"],
  ["listWatches", (c) => c.listWatches(), "GET /v1/watches"],
  [
    "createWatch",
    (c) => c.createWatch({ siren: "780129987", webhook_id: "1" }),
    "POST /v1/watches",
    { siren: "780129987", webhook_id: "1" },
  ],
  [
    "createWatch by email",
    (c) => c.createWatch({ siren: "780129987", email_to: "user@example.test" }),
    "POST /v1/watches",
    { siren: "780129987", email_to: "user@example.test" },
  ],
  [
    "watchCompaniesBulk",
    (c) => c.watchCompaniesBulk({ sirens: ["780129987", "552081317"], email_to: "user@example.test" }),
    "POST /v1/watches/bulk",
    { sirens: ["780129987", "552081317"], email_to: "user@example.test" },
  ],
  ["listAlerts", (c) => c.listAlerts(), "GET /v1/alerts"],
  ["createAlert", (c) => c.createAlert(alertParams), "POST /v1/alerts", alertParams],
  ["deleteAlert", (c) => c.deleteAlert("../webhooks/1"), "DELETE /v1/alerts/..%2Fwebhooks%2F1"],
  ["listAlertDeliveries", (c) => c.listAlertDeliveries("alr_1"), "GET /v1/alerts/alr_1/deliveries"],
  ["deleteWatch", (c) => c.deleteWatch("780129987"), "DELETE /v1/watches/780129987"],
  ["accountUsage", (c) => c.accountUsage(), "GET /v1/account/usage"],
];
for (const [name, call, expected, body] of v1Routes) {
  test(`v1 ${name}`, async (t) => {
    const server = await serve(t, ok);
    assert.deepEqual(await call(server.v1()), { data: {}, meta: {} });
    const [request] = server.requests;
    assert.equal(`${request!.method} ${request!.url}`, expected);
    assert.equal(request!.headers.authorization, "Bearer ent_test");
    assert.deepEqual(request!.body ? JSON.parse(request!.body) : undefined, body);
  });
}

test("v1 search pages follow next_cursor", async (t) => {
  const page = { total: 2, page: 1, per_page: 1, next_cursor: "c2", sirens: ["780129987"], cards: [{ siren: "780129987" }] };
  const server = await serve(t, json(200, page), json(200, { ...page, next_cursor: null }));
  const first = await server.v1().search({ naf: ["62.01Z"] });
  assert.equal(first.cards?.[0]?.siren, "780129987");
  assert.equal((await server.v1().search({ naf: ["62.01Z"], cursor: first.next_cursor! })).next_cursor, null);
  assert.equal(server.requests[1]!.url, "/v1/search?naf=62.01Z&cursor=c2");
});

test("malformed identifiers never reach the network", async (t) => {
  const server = await serve(t, ok);
  await assert.rejects(server.v1().getCompany("../webhooks"), TypeError);
  await assert.rejects(server.v1().getEstablishment("780129987"), TypeError);
  await assert.rejects(server.v1().batchCompanies(["780129987", "1"]), TypeError);
  await assert.rejects(server.v1().createWatch({ siren: "1" }), TypeError);
  await assert.rejects(server.v1().deleteWatch("1"), TypeError);
  await assert.rejects(server.v1().watchCompaniesBulk({ sirens: ["780129987", "1"] }), TypeError);
  await assert.rejects(server.v1().getCompanySignals("1"), TypeError);
  await assert.rejects(server.v1().establishments("1"), TypeError);
  await assert.rejects(server.v1().getCompanyAnnualAccounts("1"), TypeError);
  for (const id of ["780129987", "W12345678", "W75123456X", "../webhooks"]) {
    await assert.rejects(server.v1().getAssociation(id), /RNA number/);
  }
  await assert.rejects(server.v1().getCourtDecisions("1"), TypeError);
  await assert.rejects(server.v1().getProperties("1"), TypeError);
  await assert.rejects(server.v1().getContracts("1"), TypeError);
  await assert.rejects(server.v1().getHistory("1"), TypeError);
  await assert.rejects(server.v1().getGroup("1"), TypeError);
  await assert.rejects(server.v1().getCompliance("1"), TypeError);
  await assert.rejects(server.v1().getIp("1"), TypeError);
  await assert.rejects(server.v1().downloadFichePdf("1"), TypeError);
  await assert.rejects(server.v1().downloadAvisSirenePdf("1"), TypeError);
  assert.equal(server.requests.length, 0);
});

const typedErrors = [
  [401, "unauthorized", AuthenticationError, "AuthenticationError"],
  [403, "forbidden", EntrepriseError, "EntrepriseError"],
  [404, "not_found", NotFoundError, "NotFoundError"],
  [500, "internal_error", EntrepriseError, "EntrepriseError"],
] as const;
for (const [status, code, ErrorClass, name] of typedErrors) {
  test(`v1 ${status} is typed and not retried`, async (t) => {
    const server = await serve(t, v1Error(status, code));
    const error = await failure(server.v1().getCompany("780129987"));
    assert.equal(error.constructor, ErrorClass);
    assert.equal(error.name, name);
    assert.deepEqual([error.status, error.code, error.message, error.requestId], [status, code, `m:${code}`, "req_1"]);
    assert.equal(server.requests.length, 1);
  });
}

test("non-JSON errors keep the status and header request id", async (t) => {
  const server = await serve(t, (response) => response.writeHead(502, { "x-request-id": "req_h" }).end("<html>"));
  const error = await failure(server.v1({ maxRetries: 0 }).accountUsage());
  assert.deepEqual([error.status, error.code, error.requestId], [502, "http_502", "req_h"]);
});

for (const status of [429, 502, 503, 504]) {
  test(`${status} is retried until success on unmetered reads`, async (t) => {
    const server = await serve(t, v1Error(status, "busy", { "retry-after": "0" }), ok);
    await server.v1().accountUsage();
    assert.equal(server.requests.length, 2);
  });
}

test("retries are bounded by maxRetries", async (t) => {
  const server = await serve(t, v1Error(429, "rate_limited"));
  assert.ok((await failure(server.v1({ maxRetries: 1 }).accountUsage())) instanceof RateLimitError);
  assert.equal(server.requests.length, 2);
});

test("Retry-After is waited for", async (t) => {
  const server = await serve(t, v1Error(429, "rate_limited", { "retry-after": "1" }), ok);
  const start = performance.now();
  await server.v1().accountUsage();
  assert.ok(performance.now() - start >= 990);
});

test("a long Retry-After is raised immediately, in seconds or as a date", async (t) => {
  const date = new Date(Date.now() + 3_600_000).toUTCString();
  const server = await serve(
    t,
    v1Error(429, "quota_exceeded", { "retry-after": "3600" }),
    v1Error(429, "quota_exceeded", { "retry-after": date }),
  );
  assert.equal((await failure(server.v1().accountUsage())).retryAfter, 3600);
  assert.ok(Math.abs((await failure(server.v1().accountUsage())).retryAfter! - 3600) < 5);
  assert.equal(server.requests.length, 2);
});

const unsafeCalls: Record<string, (client: EntrepriseClient) => Promise<unknown>> = {
  getCompany: (client) => client.getCompany("780129987"),
  search: (client) => client.search({ q: "renault" }),
  streamProspectionExport: (client) => client.streamProspectionExport({ q: "renault" }).next(),
  createWebhook: (client) => client.createWebhook({ url: "https://a.test" }),
  batchCompanies: (client) => client.batchCompanies(["780129987"]),
  createWatch: (client) => client.createWatch({ siren: "780129987" }),
  watchCompaniesBulk: (client) => client.watchCompaniesBulk({ sirens: ["780129987"] }),
  createAlert: (client) => client.createAlert(alertParams),
  deleteWebhook: (client) => client.deleteWebhook("1"),
  deleteWatch: (client) => client.deleteWatch("780129987"),
  deleteAlert: (client) => client.deleteAlert("1"),
  establishments: (client) => client.establishments("780129987"),
  getCompanyAnnualAccounts: (client) => client.getCompanyAnnualAccounts("780129987"),
  getAssociation: (client) => client.getAssociation("W751234567"),
  searchAssociations: (client) => client.searchAssociations({ q: "judo" }),
};
for (const status of [502, 503, 504]) {
  for (const [name, post] of Object.entries(unsafeCalls)) {
    test(`${name} is not replayed on ${status}`, async (t) => {
      const server = await serve(t, v1Error(status, "unavailable"), ok);
      assert.equal((await failure(post(server.v1()))).status, status);
      assert.equal(server.requests.length, 1);
    });
  }
}

for (const [name, post] of Object.entries(unsafeCalls)) {
  test(`${name} is replayed on 429, which is refused before any write or charge`, async (t) => {
    const server = await serve(t, v1Error(429, "rate_limit_exceeded", { "retry-after": "0" }), ok);
    await post(server.v1());
    assert.equal(server.requests.length, 2);
  });
}

test("credentials in query parameters are refused without being quoted", async (t) => {
  const server = await serve(t, ok);
  for (const name of ["api_token", "api_key", "api-key", "API_Token", "Api_Key"]) {
    const params = { q: "renault", siren: "780129987", [name]: "do_not_leak" };
    const calls = [
      () => server.v2().entreprise(params),
      () => server.v2().recherche(params),
      () => server.v1().search(params),
      () => server.v1().streamProspectionExport(params).next(),
    ];
    for (const call of calls) {
      await assert.rejects(call, (error: Error) => error instanceof TypeError && !inspect(error).includes("do_not_leak"));
    }
  }
  assert.equal(server.requests.length, 0);
});

test("invalid timeouts and retry counts are refused", () => {
  const invalid = [
    ...[Infinity, NaN, -1, 0, null, "10"].map((timeoutMs) => ({ timeoutMs: timeoutMs as number })),
    ...[Infinity, NaN, -1, 1.5, null, "2"].map((maxRetries) => ({ maxRetries: maxRetries as number })),
  ];
  for (const Client of [EntrepriseClient, PappersClient]) {
    for (const options of invalid) assert.throws(() => new Client({ apiKey: "ent_test", ...options }), TypeError);
    new Client({ apiKey: "ent_test", timeoutMs: 1.5, maxRetries: 0 });
  }
});

test("the API key never appears in the client, in an error or in its causes", async (t) => {
  const apiKey = "ent_test_do_not_leak";
  const server = await serve(t, v1Error(401, "unauthorized"), (response) => response.destroy(), json(200, "oops"));
  for (const client of [server.v1({ apiKey }), server.v2({ apiKey })]) {
    assert.ok(!inspect(client, { depth: null, showHidden: true }).includes(apiKey));
  }
  for (let i = 0; i < 2; i++) {
    const error = await failure(server.v1({ apiKey }).accountUsage());
    assert.ok(!inspect(error, { depth: null, showHidden: true }).includes(apiKey));
  }
});

test("a key reflected by the server is masked in every error field", async (t) => {
  const apiKey = "ent_test_do_not_leak";
  const text = `key ${apiKey} and ${apiKey}`;
  const masked = "key [redacted] and [redacted]";
  const server = await serve(
    t,
    json(401, { error: { code: text, message: text, request_id: text } }),
    json(401, { statusCode: 401, error: text, message: text }, { "x-request-id": text }),
  );
  for (const call of [() => server.v1({ apiKey }).accountUsage(), () => server.v2({ apiKey }).suiviJetons()]) {
    const error = await failure(call());
    assert.deepEqual([error.message, error.code, error.requestId], [masked, masked, masked]);
    assert.ok(!inspect(error, { depth: null, showHidden: true }).includes(apiKey));
  }
});

test("a malformed API key is refused without being quoted", () => {
  for (const apiKey of ["", "ent_test\n", "ent_tést", undefined as unknown as string]) {
    for (const Client of [EntrepriseClient, PappersClient]) {
      assert.throws(() => new Client({ apiKey }), (error: Error) => {
        return error instanceof TypeError && !error.message.includes("ent_t");
      });
    }
  }
});

test("an unreadable body is reported without quoting it", async (t) => {
  const server = await serve(t, (response) => void response.end('{"signing_secret": "abc'));
  const error = await failure(server.v1().createWebhook({ url: "https://a.test" }));
  assert.equal(error.code, "invalid_response");
  assert.ok(!inspect(error).includes("abc"));
});

test("a stalled body times out", async (t) => {
  const server = await serve(t, (response) => void response.writeHead(200).write('{"data":'));
  assert.equal((await failure(server.v1({ timeoutMs: 50 }).accountUsage())).code, "timeout");
});

test("timeout and network failures are typed", async (t) => {
  const server = await serve(t, () => {}, (response) => response.destroy());
  const timeout = await failure(server.v1({ timeoutMs: 50 }).accountUsage());
  assert.deepEqual([timeout.status, timeout.code], [0, "timeout"]);
  assert.equal((await failure(server.v1().accountUsage())).code, "network_error");
});

test("redirects are not followed with the API key", async (t) => {
  const server = await serve(t, (response) => response.writeHead(302, { location: "/elsewhere" }).end());
  assert.equal((await failure(server.v2().suiviJetons())).status, 302);
  assert.equal(server.requests.length, 1);
});

test("export streams rows across arbitrary chunk boundaries", async (t) => {
  const payload = Buffer.from('{"siren":"1","name":"Été\u2028"}\n\n{"siren":"2"}\r\n{"siren":"3"}');
  const server = await serve(t, async (response) => {
    response.writeHead(200, { "content-type": "application/x-ndjson" });
    for (const byte of payload) {
      response.write(Buffer.from([byte]));
      await new Promise(setImmediate);
    }
    response.end();
  });
  const rows = [];
  for await (const row of server.v1().streamProspectionExport({ departments: ["75"] })) rows.push(row);
  assert.deepEqual(rows, [{ siren: "1", name: "Été\u2028" }, { siren: "2" }, { siren: "3" }]);
  assert.equal(server.requests[0]!.url, "/v1/prospection/export?departments=75&format=ndjson");
});

test("outreach export asks for the CNIL format", async (t) => {
  const server = await serve(t, (response) => void response.end('{"siren":"1","company_name":"ACME"}\n'));
  const rows = [];
  for await (const row of server.v1().streamOutreachExport({ departments: ["75"], max_rows: 500 })) rows.push(row.company_name);
  assert.deepEqual(rows, ["ACME"]);
  assert.equal(server.requests[0]!.url, "/v1/prospection/export?departments=75&max_rows=500&format=outreach_jsonl");
});

test("exports expose the truncation header once the first row is requested", async (t) => {
  const exported = (headers: Record<string, string>): Reply => (response) =>
    void response.writeHead(200, headers).end('{"siren":"1"}\n');
  const server = await serve(
    t, exported({ "x-entreprise-truncated": "true" }), exported({ "x-entreprise-truncated": "false" }), exported({}),
  );
  for (const expected of [true, false, undefined]) {
    const rows = server.v1().streamProspectionExport();
    assert.equal(rows.truncated, undefined);
    for await (const row of rows) assert.equal(row.siren, "1");
    assert.equal(rows.truncated, expected);
  }
});

// Expected value from `printf '1700000000.{"a":1}' | openssl dgst -sha256 -hmac whsec_test`, as in the API tests.
test("webhook signatures are verified", (t) => {
  const [body, secret, signedAt] = ['{"a":1}', "whsec_test", 1_700_000_000];
  const digest = "38877139021993b830af32feea6e18a8da83eb2f6e49ee50bd9e4cf4ca4d3789";
  const header = `t=${signedAt},v1=${digest}`;
  t.mock.timers.enable({ apis: ["Date"], now: signedAt * 1000 });
  assert.ok(verifyWebhookSignature(body, header, secret));
  assert.ok(verifyWebhookSignature(new TextEncoder().encode(body), header, secret));
  assert.ok(!verifyWebhookSignature(`${body} `, header, secret));
  assert.ok(!verifyWebhookSignature(body, header, "whsec_other"));
  assert.ok(!verifyWebhookSignature(body, `t=${signedAt + 1},v1=${digest}`, secret));
  const malformed = [
    "", null, undefined, digest, `v1=${digest}`, `t=x,v1=${digest}`, `t=${signedAt},v1=abc`, `${header},v0=x`, `${header}\n`,
    `t=${"9".repeat(5000)},v1=${digest}`,
  ];
  for (const value of malformed) assert.ok(!verifyWebhookSignature(body, value, secret), String(value));
  assert.throws(() => verifyWebhookSignature(body, header, ""), TypeError);
  for (const [offset, options, expected] of [
    [300, {}, true], [301, {}, false], [-300, {}, true], [-301, {}, false],
    [301, { toleranceSeconds: 600 }, true], [11, { toleranceSeconds: 10 }, false],
    [0, { toleranceSeconds: NaN }, false], [0, { toleranceSeconds: Infinity }, false],
    [0, { toleranceSeconds: -Infinity }, false], [0, { toleranceSeconds: -1 }, false],
  ] as const) {
    t.mock.timers.setTime((signedAt + offset) * 1000);
    assert.equal(verifyWebhookSignature(body, header, secret, options), expected, `${offset}`);
  }
});

test("export yields before the end, and leaving the loop closes the connection", async (t) => {
  let closed!: () => void;
  const connectionClosed = new Promise<void>((resolve) => (closed = resolve));
  const server = await serve(t, (response) => {
    response.on("close", closed);
    response.write('{"siren":"1"}\n');
  });
  for await (const row of server.v1().streamProspectionExport()) {
    assert.equal(row.siren, "1");
    break;
  }
  await connectionClosed;
});

test("a slow consumer does not trigger the timeout, a stalled server does", async (t) => {
  const server = await serve(t, (response) => void response.write('{"siren":"1"}\n{"siren":"2"}\n'));
  const rows = server.v1({ timeoutMs: 100 }).streamProspectionExport();
  await rows.next();
  await new Promise((resolve) => setTimeout(resolve, 200));
  assert.deepEqual((await rows.next()).value, { siren: "2" });
  assert.equal((await failure(rows.next())).code, "timeout");
});

test("export fails on a cut connection, a corrupt row and an API error", async (t) => {
  const server = await serve(
    t,
    (response) => void response.write('{"siren":"1"}\n', () => response.destroy()),
    (response) => void response.end('{"siren":\n'),
    v1Error(401, "unauthorized"),
  );
  const drain = async () => {
    for await (const _ of server.v1().streamProspectionExport());
  };
  assert.equal((await failure(drain())).code, "network_error");
  assert.equal((await failure(drain())).code, "invalid_response");
  assert.equal((await failure(drain())).status, 401);
});

test("v2 entreprise parses the Pappers shape and authenticates with api-key", async (t) => {
  const full = { siren: "780129987", nom_entreprise: "RENAULT SAS", personne_morale: true, finances: null };
  const bySiret = { siren: "780129987", etablissement: { siret: "78012998703591" } };
  const server = await serve(t, json(200, full), json(206, bySiret));
  assert.deepEqual(await server.v2().entreprise({ siren: "780129987" }), full);
  const company = await server.v2().entreprise({ siren: "552081317", siret: "78012998703591" });
  assert.equal(company.etablissement?.siret, "78012998703591");
  assert.equal(server.requests[0]!.headers["api-key"], "ent_test");
  assert.equal(server.requests[1]!.url, "/v2/entreprise?siren=552081317&siret=78012998703591");
});

test("each client calls its own host by default, with its own auth header", async (t) => {
  const fetched = t.mock.method(globalThis, "fetch", async () => Response.json({}));
  await new EntrepriseClient({ apiKey: "ent_test" }).getCompany("780129987");
  await new PappersClient({ apiKey: "ent_test" }).entreprise({ siren: "780129987" });
  const sent = fetched.mock.calls.map(({ arguments: [url, init] }) => [url, init?.headers]);
  assert.deepEqual(sent, [
    [
      "https://api.entreprise.dev/v1/companies/780129987",
      { authorization: "Bearer ent_test", accept: "application/json" },
    ],
    [
      "https://compat.entreprise.dev/v2/entreprise?siren=780129987",
      { "api-key": "ent_test", accept: "application/json" },
    ],
  ]);
});

test("v2 recherche paginates by cursor and keeps 0/1 booleans", async (t) => {
  const resultats = [{ siren: "780129987", entreprise_cessee: 0 }];
  const server = await serve(t, json(200, { resultats, total: 2, curseurSuivant: "c+2=" }), json(200, { resultats, total: 2 }));
  const pappers = server.v2();
  const page = await pappers.recherche({ q: "renault", curseur: "*", par_curseur: 10 });
  assert.equal(page.resultats[0]!.entreprise_cessee, 0);
  const end = await pappers.recherche({ q: "renault", curseur: page.curseurSuivant!, par_curseur: 10 });
  assert.equal(end.curseurSuivant, undefined);
  assert.equal(new URL(server.requests[1]!.url, "http://x").searchParams.get("curseur"), page.curseurSuivant);
});

test("v2 suggestions, suiviJetons and documents", async (t) => {
  const jetons = { jetons_abonnement: 10, jetons_abonnement_utilises: 2, jetons_pay_as_you_go_restants: 0, jetons_utilises: 2, jetons_restants: 8 };
  const pdf = Buffer.from([0x25, 0x50, 0x44, 0x46, 0xff, 0x00]);
  const server = await serve(
    t,
    json(200, { resultats_nom_entreprise: [{ siren: "552081317" }] }),
    json(200, jetons),
    ...Array.from(
      { length: 3 },
      () => (response: ServerResponse) =>
        void response.writeHead(200, { "content-type": "application/pdf" }).end(pdf),
    ),
  );
  const pappers = server.v2();
  const suggestions = await pappers.suggestions({ q: "renault", longueur: 5 });
  assert.equal(suggestions.resultats_nom_entreprise?.[0]?.siren, "552081317");
  assert.deepEqual(await pappers.suiviJetons(), jetons);
  assert.deepEqual(Buffer.from(await pappers.documentStatuts("780129987")), pdf);
  assert.deepEqual(Buffer.from(await pappers.documentComptesAnnuels("780129987", { annee: 2024 })), pdf);
  assert.deepEqual(Buffer.from(await pappers.documentTelechargement("a.b+c")), pdf);
  assert.deepEqual(server.requests.map((request) => request.url), [
    "/v2/suggestions?q=renault&longueur=5",
    "/v2/suivi-jetons",
    "/v2/document/statuts?siren=780129987",
    "/v2/document/comptes-annuels?siren=780129987&annee=2024",
    "/v2/document/telechargement?token=a.b%2Bc",
  ]);
});

test("v2 flat errors are mapped", async (t) => {
  const server = await serve(t, json(404, { statusCode: 404, error: "Not Found", message: "Introuvable" }));
  const error = await failure(server.v2().entreprise({ siren: "999999998" }));
  assert.deepEqual([error.status, error.code, error.message], [404, "Not Found", "Introuvable"]);
});

const SIGNALS: CompanySignals = {
  siren: "780129987",
  health: {
    status: "active", age_years: 70, has_collective_procedure: false, collective_procedures_count: 0,
    latest_collective_date: null, latest_collective_nature: null, bodacc_notices_count: 12,
  },
  financials: {
    latest_fiscal_year: 2024, public_years_count: 2, confidential_years_count: 0, revenue_eur: 1_200_000.5,
    net_income_eur: 60_000, revenue_growth_yoy_pct: 20.01, net_margin_pct: 5, is_profitable: true,
    accounts_confidential: false,
  },
  governance: {
    is_legal_entity: true, directors_count: 3, has_recent_director_change_12m: false,
    latest_director_appointment: "2021-05-04", capital_eur: 37_000,
  },
  workforce: { is_employer: true, employee_band: "53", employees_min: 10_000, employees_max: null, establishments_count: 9 },
  compliance: {
    is_diffusible: true, commercial_opt_out: null, tva_number: "FR66780129987", is_ess: false,
    is_societe_a_mission: null, conventions_collectives_count: 1,
  },
  documents: { total_public_documents: 4, has_statuts: true, has_annual_accounts: true, latest_filing_date: "2025-06-30" },
  freshness: { corpus_generation: "202612", corpus_date: "2026-12-01", enriched_at: null, stale: false, partial: false },
};
const DECISIONS: CourtDecisionsPage = {
  total: 1, page: 0, page_size: 10, query_used: "780129987",
  decisions: [{
    id: "5fca", jurisdiction: "cc", chamber: "soc", number: "19-10.001", ecli: null, decision_date: "2020-12-02",
    solution: "rejet", publication: ["b"], summary: null, themes: ["contrat"],
    url: "https://www.courdecassation.fr/decision/5fca",
  }],
};

const NOTICES: BodaccNotice[] = [
  { id: "C1", famille: "dpc", depot: { date_cloture: "2025-12-31", type_depot: "Comptes annuels", descriptif: "d", confidentiel: true } },
  {
    id: "A2", famille: "vente", date_debut_activite: "2026-01-01", modification: "m", modification_topics: ["head_office", "capital"],
    vente: {
      categorie: "c", origine_fonds: "o", prix_euros: 150_000, devise: "EUR", date_acte: "2025-12-20",
      publicite_legale: "p", opposition: "o", vendeurs: [{ denomination: "V", siren: "780129987" }], acquereurs: [{ denomination: "A" }],
    },
  },
  {
    id: "A3", famille: "collective", famille_jugement: "f", type_jugement: "annulation", date_cessation_activite: "2025-11-30",
    avis_precedent: { publication: "A", numero_parution: "20250001", date_parution: "2025-01-02", numero_annonce: "7" },
    annule_par: "A9",
  },
];

test("v1 BODACC notices are typed and paginated", async (t) => {
  const server = await serve(
    t,
    json(200, { data: NOTICES, meta: { total: 4, truncated: true, next_cursor: "c2" } }),
    json(200, { data: [{ id: "A4" }], meta: { total: 4, truncated: false } }),
  );
  const first: ApiResponse<BodaccNotice[]> = await server.v1().getBodacc("780129987", { limit: 3 });
  assert.deepEqual(first.data, NOTICES);
  const topics: string[] | undefined = first.data[1]!.modification_topics;
  assert.deepEqual(topics, ["head_office", "capital"]);
  const closing: string | undefined = first.data[0]?.depot?.date_cloture;
  const price: number | undefined = first.data[1]?.vente?.prix_euros;
  assert.deepEqual([closing, price, first.meta.total, first.meta.truncated], ["2025-12-31", 150_000, 4, true]);
  const last = await server.v1().getBodacc("780129987", { limit: 3, cursor: first.meta.next_cursor! });
  assert.equal(last.meta.next_cursor, undefined);
  assert.equal(server.requests[1]!.url, "/v1/companies/780129987/bodacc?limit=3&cursor=c2");
});

test("v1 signals and court decisions are typed", async (t) => {
  const server = await serve(t, json(200, { data: SIGNALS, meta: {} }), json(200, { data: DECISIONS, meta: { source: "judilibre" } }));
  const signals: ApiResponse<CompanySignals> = await server.v1().getCompanySignals("780129987");
  assert.deepEqual(signals.data, SIGNALS);
  const growth: number | null = signals.data.financials.revenue_growth_yoy_pct;
  assert.equal(growth, 20.01);
  const rulings: CourtDecisionsResponse = await server.v1().getCourtDecisions("780129987");
  assert.deepEqual(rulings.data, DECISIONS);
  const source: string = rulings.meta.source;
  assert.equal(source, "judilibre");
});

const PROPERTIES: CompanyProperties = {
  parcelles: {
    total: 1,
    items: [
      {
        code_departement: "75",
        code_commune: "75111",
        idu: "751110000AB0012",
        section: "AB",
        numero: "12",
        groupe_personne: "5"
      }
    ]
  },
  locaux: {
    total: 1,
    items: [
      {
        adresse: "1 RUE A",
        nature_local: "LOCAL COMMERCIAL"
      }
    ]
  }
};
const CONTRACTS: CompanyContracts = {
  titulaire: {
    total: 1,
    items: [
      {
        id: "1",
        montant: 150000,
        date_notification: "2026-03-02",
        siret: "78012998703591",
        acheteur: {
          siren: "217500016",
          siret: "21750001600019",
          nom: "VILLE DE PARIS"
        }
      }
    ]
  },
  acheteur: {
    total: 1,
    items: [
      {
        id: "2",
        siret: null,
        titulaire: null
      }
    ]
  }
};
const HISTORY: CompanyHistory = {
  periodes: {
    total: 1,
    items: [
      {
        date_debut: "2020-01-01",
        denomination: "A",
        employeur: true
      }
    ]
  },
  predecesseurs: {
    total: 1,
    items: [
      {
        siret: "78012998703591",
        date_lien: "2020-01-01",
        transfert_siege: true,
        continuite_economique: true,
        etablissement: {
          siren: "552100554",
          siret: "55210055400013"
        }
      }
    ]
  },
  successeurs: {
    total: 0,
    items: []
  },
  siege: {
    siret: "78012998703591",
    predecesseurs: [],
    successeurs: []
  }
};
const GROUP: CompanyGroup = {
  lei: "L1",
  parent_direct: {
    lei: "L2",
    siren: null,
    denomination: "B",
    pays: "FR",
    depuis: "2020-01-01"
  },
  parent_ultime: null,
  exceptions: [
    {
      parent: "ultimate",
      motif: "NON_CONSOLIDATING"
    }
  ],
  filiales_directes: {
    total: 0,
    items: []
  },
  filiales_ultimes: {
    total: 0,
    items: []
  }
};
const COMPLIANCE: CompanyCompliance = {
  annuaire: {
    total: 1,
    items: [
      {
        est_ess: true,
        liste_idcc: [
          "1486"
        ]
      }
    ]
  },
  finess: {
    total: 1,
    items: [
      {
        finess_juridique: "750000001",
        etablissements: [
          {
            finess: "750000002"
          }
        ]
      }
    ]
  },
  hatvp: {
    total: 1,
    items: [
      {
        denomination: "A",
        secteurs: [
          "Industrie"
        ]
      }
    ]
  },
  cnil_dpo: {
    total: 1,
    items: [
      {
        type_dpo: "Personne morale",
        organisme_designe: {
          siren: "552100554",
          nom: "B"
        }
      }
    ]
  },
  jade: {
    total: 1,
    items: [
      {
        id: "J1",
        correspondance: "nom"
      }
    ]
  },
  conventions_collectives: [
    {
      idcc: "1486",
      etat: "VIGUEUR_ETEN"
    }
  ]
};
const IP: CompanyIp = {
  marques: {
    total: 1,
    items: [
      {
        numero: "1",
        titre: "T",
        classes: [
          "12"
        ],
        deposants: [
          {
            siren: "780129987",
            nom: "A"
          }
        ]
      }
    ]
  },
  brevets: {
    total: 0,
    items: []
  },
  dessins: {
    total: 0,
    items: []
  }
};

const SOURCES = [
  "dgfip_local",
  "decp_local",
  "sirene_history_local",
  "gleif_local",
  "compliance_local",
  "inpi_pi_local",
] as const satisfies readonly LocalDataSource[];

test("v1 local datasets are typed", async (t) => {
  const payloads = [PROPERTIES, CONTRACTS, HISTORY, GROUP, COMPLIANCE, IP];
  const metas: LocalDataMeta[] = SOURCES.map((source) => ({ source, page: 2, per_page: 1 }));
  const server = await serve(t, ...payloads.map((data, index) => json(200, { data, meta: metas[index] })));
  const client = server.v1();
  const properties: LocalDataResponse<CompanyProperties> = await client.getProperties("780129987");
  const contracts: LocalDataResponse<CompanyContracts> = await client.getContracts("780129987");
  const history: LocalDataResponse<CompanyHistory> = await client.getHistory("780129987");
  const group: LocalDataResponse<CompanyGroup> = await client.getGroup("780129987");
  const compliance: LocalDataResponse<CompanyCompliance> = await client.getCompliance("780129987");
  const ip: LocalDataResponse<CompanyIp> = await client.getIp("780129987");
  assert.deepEqual([properties, contracts, history, group, compliance, ip].map(({ data }) => data), payloads);
  const answers = [properties, contracts, history, group, compliance, ip];
  const read = answers.map(({ meta }): [LocalDataSource, number, number] => [meta.source, meta.page, meta.per_page]);
  assert.deepEqual(read, SOURCES.map((source) => [source, 2, 1]));
});

test("v1 local datasets keep the null siret of a masked establishment", async (t) => {
  const none = { total: 0, items: [] };
  const link = { date_lien: "2020-01-01", siret: null, etablissement: { siren: "552100554", siret: null } };
  const contracts: CompanyContracts = {
    titulaire: { total: 1, items: [{ id: "M1", siret: null, acheteur: { siren: "552100554", siret: null, nom: "B" } }] },
    acheteur: none,
  };
  const history: CompanyHistory = { periodes: none, predecesseurs: { total: 1, items: [link] }, successeurs: none };
  const facility: HealthFacility = { finess: "750000002", siren: "780129987", siret: "78012998703591" };
  const compliance: CompanyCompliance = {
    ...COMPLIANCE,
    finess: { total: 1, items: [{ finess_juridique: "750000001", etablissements: [facility] }] },
    cnil_dpo: { total: 1, items: [{ organisme_designe: { siren: "552100554", siret: null, nom: "B" } }] },
  };
  const server = await serve(t, ...[contracts, history, compliance].map((data) => json(200, { data, meta: {} })));
  const client = server.v1();
  const party: ContractParty | null | undefined = (await client.getContracts("780129987")).data.titulaire.items[0]!.acheteur;
  const succession: EstablishmentSuccession = (await client.getHistory("780129987")).data.predecesseurs.items[0]!;
  const { data } = await client.getCompliance("780129987");
  const organisation: DpoOrganisation | null | undefined = data.cnil_dpo.items[0]!.organisme_designe;
  assert.deepEqual([party?.siret, succession.siret, succession.etablissement?.siret, organisation?.siret], [null, null, null, null]);
  assert.deepEqual(data.finess.items[0]!.etablissements, [facility]);
  const isExact: [
    Exact<ContractParty["siret"], string | null | undefined>,
    Exact<LinkedEstablishment["siret"], string | null | undefined>,
    Exact<DpoOrganisation["siret"], string | null | undefined>,
    Exact<Pick<HealthFacility, "siren" | "siret">, { siren?: string; siret?: string }>,
  ] = [true, true, true, true];
  assert.ok(isExact);
});

type Item<T> = T extends DatasetSection<infer Row> ? Row : never;
type Exact<A, B> = (<X>() => X extends A ? 1 : 2) extends <X>() => X extends B ? 1 : 2 ? true : false;
type OptionalKeys<T> = { [K in keyof T]-?: object extends Pick<T, K> ? K : never }[keyof T];

test("v1 local datasets state which keys may be omitted or null", () => {
  type Parcel = Item<CompanyProperties["parcelles"]>;
  type Premises = Item<CompanyProperties["locaux"]>;
  type Succession = Item<CompanyHistory["predecesseurs"]>;
  type Entity = NonNullable<CompanyGroup["parent_direct"]>;
  type Health = Item<CompanyCompliance["finess"]>;
  type Decision = Item<CompanyCompliance["jade"]>;
  type Title = Item<CompanyIp["marques"]>;
  type Name = string | null;
  const isExact: [
    Exact<Parcel, Partial<Record<keyof Parcel, string>>>,
    Exact<Premises, Partial<Record<keyof Premises, string>>>,
    Exact<Item<CompanyContracts["titulaire"]>["siret"], Name>,
    Exact<Exclude<keyof Succession, OptionalKeys<Succession>>, "siret" | "etablissement">,
    Exact<Succession["siret"], Name>,
    Exact<null extends Succession["etablissement"] ? true : false, true>,
    Exact<Entity, { lei: string; siren: Name; denomination: Name; pays: Name; depuis: Name }>,
    Exact<CompanyGroup["exceptions"][number], { parent: string; motif: string }>,
    Exact<Health["finess_juridique"], string>,
    Exact<undefined extends Health["etablissements"] ? true : false, false>,
    Exact<Pick<Decision, "id" | "correspondance">, { id: string; correspondance: "nom" }>,
    Exact<CompanyCompliance["conventions_collectives"][number]["idcc"], string>,
    Exact<Title["numero"], string>,
    Exact<Title["deposants"], { siren: string; nom: Name }[]>,
  ] = [true, true, true, true, true, true, true, true, true, true, true, true, true, true];
  assert.ok(isExact);
});

const PDF = Buffer.from([0x25, 0x50, 0x44, 0x46, 0xff, 0x00]);
const pdf: Reply = (response) => void response.writeHead(200, { "content-type": "application/pdf" }).end(PDF);
type Clients = Awaited<ReturnType<typeof serve>>;
const pdfRoutes: [string, (server: Clients) => Promise<Uint8Array>][] = [
  ["/v1/companies/780129987/fiche.pdf", (s) => s.v1().downloadFichePdf("780129987")],
  ["/v1/companies/780129987/avis-sirene.pdf", (s) => s.v1().downloadAvisSirenePdf("780129987")],
  ["/v2/document/statuts?siret=78012998703591&annee=2024", (s) => s.v2().documentStatuts("78012998703591", { annee: 2024 })],
  ["/v2/document/comptes-annuels?siret=78012998703591", (s) => s.v2().documentComptesAnnuels("78012998703591")],
  ["/v2/document/extrait_pappers?siret=78012998703591", (s) => s.v2().extraitPappers("78012998703591")],
  ["/v2/document/extrait_inpi?siret=78012998703591", (s) => s.v2().extraitInpi("78012998703591")],
  ["/v1/documents/download?token=a.b%2Bc", (s) => s.v1().downloadDocument("a.b+c")],
  ["/v2/document/extrait_pappers?siren=780129987", (s) => s.v2().extraitPappers("780129987")],
  ["/v2/document/extrait_inpi?siren=780129987", (s) => s.v2().extraitInpi("780129987")],
  ["/v2/document/avis_situation_insee?siren=780129987", (s) => s.v2().avisSituationInsee("780129987")],
  ["/v2/document/avis_situation_insee?siret=78012998703591", (s) => s.v2().avisSituationInsee("78012998703591")],
];
for (const [url, download] of pdfRoutes) {
  test(`${url} returns the PDF bytes, or a typed error`, async (t) => {
    const server = await serve(t, pdf, v1Error(404, "not_found"));
    const bytes = await download(server);
    assert.ok(bytes instanceof Uint8Array);
    assert.deepEqual(Buffer.from(bytes), PDF);
    assert.equal(server.requests[0]!.url, url);
    assert.equal(server.requests[0]!.headers.accept, "application/pdf");
    assert.equal((await failure(download(server))).status, 404);
  });
}

test("establishments and intellectual property coverage are typed", async (t) => {
  const page: EstablishmentsResponse = {
    data: { siren: "780129987", total: 226, etablissements: [{ siret: "78012998704037", siege: true }] },
    meta: { source: "sirene_local", page: 1, per_page: 1 },
  };
  const ip: CompanyIp = {
    ...IP,
    coverage: { marques: "loaded", brevets: "partial", dessins: "unavailable" },
    as_of: { marques: "2026-12-01", brevets: "2026-12-01", dessins: null },
  };
  const server = await serve(t, json(200, page), json(200, { data: ip, meta: {} }));
  const found = await server.v1().establishments("780129987", { per_page: 1 });
  const siret: string | undefined = found.data.etablissements[0]?.siret;
  assert.deepEqual([found, siret], [page, "78012998704037"]);
  assert.deepEqual((await server.v1().getIp("780129987")).data, ip);
});

test("v1 accounts, associations and profile are typed", async (t) => {
  const accounts: AnnualAccountsResponse = {
    data: [{
      id: "f1", date_cloture: "2024-12-31", date_depot: null, type_bilan: "C", confidentiality: null, is_confidential: false,
      pages: [{ numero: 1, liasses: [{ code: "FL", m1: 10 }] }],
    }],
    meta: { source: "inpi_rne_local", count: 1 },
  };
  const associations: AssociationsResponse = {
    data: [{ rna_id: "W751234567", titre: "JUDO", position: "A" }],
    meta: { source: "rna_local", count: 1, page: 1, per_page: 20 },
  };
  const profile: CompanyProfile = {
    siren: "780129987", statut_rne: null, annee_effectif: 2023, est_rge: true, activites_rne: ["a"],
    enrichment: { idcc: [{ code: "650" }], egapro_score: 90 },
    provenance: [{ section: "s", source: "insee", source_url: null, collected_at: "2026-12-01T00:00:00Z" }],
  };
  const server = await serve(t, json(200, accounts), json(200, associations), json(200, { data: profile, meta: {} }));
  const filings = await server.v1().getCompanyAnnualAccounts("780129987");
  const amount: number | undefined = filings.data[0]?.pages[0]?.liasses[0]?.m1;
  assert.deepEqual([filings, amount], [accounts, 10]);
  const found = await server.v1().searchAssociations({ q: "judo" });
  const title: string | undefined = found.data[0]?.titre;
  assert.deepEqual([found, title], [associations, "JUDO"]);
  const { data } = await server.v1().getCompany("780129987");
  const score: number | undefined = data.enrichment?.egapro_score;
  const source: string | undefined = data.provenance?.[0]?.source;
  assert.deepEqual([data, score, source], [profile, 90, "insee"]);
});

test("v2 comptes, searchDocuments and association", async (t) => {
  const accounts = { "2024": [{ date_cloture: "2024-12-31", sections: [], ratios: { BFR: null } }] };
  const association = { id_association: "W393000078", denomination: null };
  const documents = { resultats: [], total: 0, page: 1 };
  const server = await serve(t, json(200, accounts), json(200, documents), json(200, association));
  const pappers = server.v2();
  assert.deepEqual(await pappers.comptes({ siren: "780129987", annee: "2023,2024" }), accounts);
  assert.deepEqual(await pappers.searchDocuments({ siren: "780129987", par_page: 5 }), documents);
  assert.deepEqual(await pappers.association({ id_association: "W393000078" }), association);
  assert.deepEqual(server.requests.map((request) => request.url), [
    "/v2/entreprise/comptes?siren=780129987&annee=2023%2C2024",
    "/v2/recherche-documents?siren=780129987&par_page=5",
    "/v2/association?id_association=W393000078",
  ]);
});

test("v2 searchDirectors and searchPublications", async (t) => {
  const directors: PappersPage<PappersDirigeant> = {
    resultats: [{ nom: "DUPONT", prenom: "Zoé", personne_morale: false, nb_entreprises_total: 1, entreprises: [{ siren: "780129987" }] }],
    total: 1,
    page: 2,
  };
  const publications: PappersPage<PappersPublication> = {
    resultats: [
      {
        siren: "780129987",
        type: "Procédure collective",
        date: "2025-02-03",
        contenu: "Procédure collective",
        entreprise: { siren: "780129987", nom_entreprise: "RENAULT SAS" },
      },
    ],
    total: 1,
    page: 1,
  };
  const server = await serve(t, json(200, directors), json(200, publications));
  const found = await server.v2().searchDirectors({ q: "a&b", nom_dirigeant: "dupont", prenom_dirigeant: "zoé", page: 2, par_page: 5 });
  assert.deepEqual(found, directors);
  assert.equal(found.resultats[0]?.entreprises?.[0]?.siren, "780129987");
  const legacy: PappersPublicationCompany = { siren: "780129987" };
  assert.equal(legacy.nom_entreprise, undefined);
  const notices = await server.v2().searchPublications({
    q: "vente",
    siren: "780129987",
    type_publication: "collective",
    date_publication_min: "2025-01-01",
    date_publication_max: "2025-12-31",
    page: 1,
    par_page: 10,
  });
  assert.deepEqual(notices, publications);
  const [notice] = notices.resultats;
  assert.equal(notice?.entreprise.nom_entreprise, "RENAULT SAS");
  assert.deepEqual(server.requests.map((request) => request.url), [
    "/v2/recherche-dirigeants?q=a%26b&nom_dirigeant=dupont&prenom_dirigeant=zo%C3%A9&page=2&par_page=5",
    "/v2/recherche-publications?q=vente&siren=780129987&type_publication=collective" +
      "&date_publication_min=2025-01-01&date_publication_max=2025-12-31&page=1&par_page=10",
  ]);
});

test("getCompanySignals returns typed director_sanction_hits with both confidences", async (t) => {
  const hits: DirectorSanctionHit[] = [
    {
      registre_id: "11",
      normalized_name: "GELEE ROSE",
      confidence: "exact_name_and_birth_month",
      nom: "GELEE",
      prenom: "Rose",
      qualite: "Président de SAS",
      source: "dg_tresor",
      verification_required: true,
    },
    {
      registre_id: "12",
      normalized_name: "MARTIN ZOE",
      confidence: "name_homonym_warning",
      nom: "MARTIN",
      prenom: "Zoé",
      qualite: null,
      source: "dg_tresor",
      verification_required: true,
    },
  ];
  const signals: CompanySignals = { ...SIGNALS, director_sanction_hits: hits };
  const server = await serve(t, json(200, { data: signals, meta: {} }));
  const { data } = await server.v1().getCompanySignals("780129987");
  const received: DirectorSanctionHit[] | undefined = data.director_sanction_hits;
  assert.deepEqual(received, hits);
  const confidences: DirectorSanctionHit["confidence"][] | undefined = received?.map((hit) => hit.confidence);
  assert.deepEqual(confidences, ["exact_name_and_birth_month", "name_homonym_warning"]);
});
