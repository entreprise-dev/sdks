import { EntrepriseError, errorFromResponse } from "./errors.ts";

export interface ClientOptions {
  apiKey: string;
  /** Includes the version segment, e.g. `https://api.entreprise.dev/v1`. */
  baseUrl?: string;
  /** Maximum wait for response headers, then for the body (or for each chunk of a stream). Default 30 000. */
  timeoutMs?: number;
  /** Extra attempts after a 429, 502, 503 or 504. Default 2. */
  maxRetries?: number;
}

export interface ApiRequest {
  path: string;
  query?: object;
  method?: "GET" | "POST" | "DELETE";
  body?: unknown;
  /** Set to false when a gateway error may hide a write or a charge that succeeded. */
  idempotent?: boolean;
}

/** Rows of an export. Leaving the loop early closes the connection. */
export interface ExportStream<T> extends AsyncGenerator<T, void, undefined> {
  /**
   * True when more companies match than the export delivers, because of `max_rows` or of the monthly row quota.
   * Undefined until the first row is requested.
   */
  readonly truncated: boolean | undefined;
}

const MAX_BACKOFF_MS = 8_000;
const MAX_RETRY_AFTER_SECONDS = 30;
const GATEWAY_ERRORS = [502, 503, 504];
// `token` stays allowed: it is the short-lived signed token of a PDF download.
const CREDENTIAL_PARAM = /^api(_token|[_-]key)$/i;

class Deadline {
  readonly #controller = new AbortController();
  readonly #timeoutMs: number;

  constructor(timeoutMs: number) {
    this.#timeoutMs = timeoutMs;
  }

  get signal(): AbortSignal {
    return this.#controller.signal;
  }

  abort(): void {
    this.#controller.abort();
  }

  async run<T>(operation: () => Promise<T>): Promise<T> {
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      this.abort();
    }, this.#timeoutMs);
    try {
      return await operation();
    } catch (cause) {
      throw timedOut
        ? new EntrepriseError(`No response within ${this.#timeoutMs} ms`, { code: "timeout", cause })
        : new EntrepriseError("Network request failed", { code: "network_error", cause });
    } finally {
      clearTimeout(timer);
    }
  }
}

function buildUrl(baseUrl: string, { path, query = {} }: ApiRequest): string {
  const search = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    if (CREDENTIAL_PARAM.test(name)) {
      throw new TypeError("Credentials are not accepted as query parameters: pass apiKey to the client");
    }
    if (value !== undefined && value !== null) search.set(name, String(value));
  }
  const params = search.toString();
  return `${baseUrl}${path}${params && `?${params}`}`;
}

function retryDelayMs(error: EntrepriseError, attempt: number, request: ApiRequest): number | undefined {
  const retryable = error.status === 429 || (GATEWAY_ERRORS.includes(error.status) && request.idempotent !== false);
  const retryAfter = error.retryAfter ?? 0;
  // A long Retry-After means an exhausted quota: surface it instead of blocking the caller.
  if (!retryable || retryAfter > MAX_RETRY_AFTER_SECONDS) return undefined;
  return retryAfter * 1000 + Math.random() * Math.min(MAX_BACKOFF_MS, 500 * 2 ** attempt);
}

function parseJson<T>(text: string, status: number): T {
  try {
    return JSON.parse(text) as T;
  } catch {
    // The parser's own message quotes the body, which may hold a signing secret.
    throw new EntrepriseError("Response is not valid JSON", { status, code: "invalid_response" });
  }
}

// `fetch` quotes an invalid header value in its error, so a malformed key must never reach it.
function checkedKey(apiKey: string): string {
  if (typeof apiKey !== "string" || !/^[\x21-\x7e]+$/.test(apiKey)) {
    throw new TypeError("apiKey must be a non-empty string of printable ASCII characters");
  }
  return apiKey;
}

function checkedTimeout(timeoutMs: number): number {
  if (!Number.isFinite(timeoutMs) || timeoutMs <= 0) throw new TypeError("timeoutMs must be a finite positive number");
  return timeoutMs;
}

function checkedRetries(maxRetries: number): number {
  if (!Number.isInteger(maxRetries) || maxRetries < 0) throw new TypeError("maxRetries must be a non-negative integer");
  return maxRetries;
}

export class Transport {
  readonly #apiKey: string;
  readonly #baseUrl: string;
  readonly #headers: Record<string, string>;
  readonly #timeoutMs: number;
  readonly #maxRetries: number;

  constructor(options: ClientOptions, defaultBaseUrl: string, authHeaders: (apiKey: string) => Record<string, string>) {
    this.#baseUrl = (options.baseUrl ?? defaultBaseUrl).replace(/\/+$/, "");
    this.#apiKey = checkedKey(options.apiKey);
    this.#headers = authHeaders(this.#apiKey);
    this.#timeoutMs = checkedTimeout(options.timeoutMs === undefined ? 30_000 : options.timeoutMs);
    this.#maxRetries = checkedRetries(options.maxRetries === undefined ? 2 : options.maxRetries);
  }

  async json<T>(request: ApiRequest): Promise<T> {
    const { response, deadline } = await this.#open(request, "application/json");
    return parseJson<T>(await deadline.run(() => response.text()), response.status);
  }

  async bytes(request: ApiRequest, accept: string): Promise<Uint8Array> {
    const { response, deadline } = await this.#open(request, accept);
    return new Uint8Array(await deadline.run(() => response.arrayBuffer()));
  }

  ndjson<T>(request: ApiRequest): ExportStream<T> {
    let truncated: boolean | undefined;
    const rows = this.#rows<T>(request, (headers) => {
      const value = headers.get("x-entreprise-truncated");
      truncated = value === null ? undefined : value === "true";
    });
    return Object.defineProperty(rows, "truncated", { get: () => truncated }) as ExportStream<T>;
  }

  async *#rows<T>(request: ApiRequest, onHeaders: (headers: Headers) => void): AsyncGenerator<T, void, undefined> {
    const { response, deadline } = await this.#open(request, "application/x-ndjson");
    onHeaders(response.headers);
    const reader = response.body?.getReader();
    if (!reader) return;
    const decoder = new TextDecoder();
    let pending = "";
    try {
      for (;;) {
        const { done, value } = await deadline.run(() => reader.read());
        pending += done ? `${decoder.decode()}\n` : decoder.decode(value, { stream: true });
        const lines = pending.split("\n");
        pending = lines.pop() ?? "";
        for (const line of lines) {
          if (line.trim()) yield parseJson<T>(line, response.status);
        }
        if (done) return;
      }
    } finally {
      deadline.abort();
    }
  }

  async #open(request: ApiRequest, accept: string): Promise<{ response: Response; deadline: Deadline }> {
    const init: RequestInit = {
      method: request.method ?? "GET",
      headers: { ...this.#headers, accept },
      // Following a redirect could forward the API key to another origin.
      redirect: "manual",
    };
    if (request.body !== undefined) {
      init.headers = { ...init.headers, "content-type": "application/json" };
      init.body = JSON.stringify(request.body);
    }
    const url = buildUrl(this.#baseUrl, request);
    for (let attempt = 0; ; attempt++) {
      const deadline = new Deadline(this.#timeoutMs);
      const response = await deadline.run(() => fetch(url, { ...init, signal: deadline.signal }));
      if (response.ok) return { response, deadline };
      const text = await deadline.run(() => response.text()).catch(() => "");
      const error = errorFromResponse(response, text, this.#apiKey);
      const delay = attempt < this.#maxRetries ? retryDelayMs(error, attempt, request) : undefined;
      if (delay === undefined) throw error;
      await new Promise((resolve) => setTimeout(resolve, delay));
    }
  }
}
