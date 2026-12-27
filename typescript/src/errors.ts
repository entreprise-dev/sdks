export interface ErrorDetails {
  status?: number;
  code: string;
  requestId?: string | undefined;
  retryAfter?: number | undefined;
  cause?: unknown;
}

/** Any API or network failure. */
export class EntrepriseError extends Error {
  override readonly name: string = "EntrepriseError";
  /** HTTP status, or 0 when no usable response was received. */
  readonly status: number;
  readonly code: string;
  readonly requestId: string | undefined;
  /** Seconds. */
  readonly retryAfter: number | undefined;

  constructor(message: string, details: ErrorDetails) {
    super(message, { cause: details.cause });
    this.status = details.status ?? 0;
    this.code = details.code;
    this.requestId = details.requestId;
    this.retryAfter = details.retryAfter;
  }
}

/** 401: missing, invalid or revoked API key. */
export class AuthenticationError extends EntrepriseError {
  override readonly name = "AuthenticationError";
}

/** 404: unknown, non-diffusible or opted-out company. */
export class NotFoundError extends EntrepriseError {
  override readonly name = "NotFoundError";
}

/** 429: too many requests, or monthly quota used up (`code` is `quota_exceeded`). */
export class RateLimitError extends EntrepriseError {
  override readonly name = "RateLimitError";
}

const ERROR_BY_STATUS: Record<number, typeof EntrepriseError> = {
  401: AuthenticationError,
  404: NotFoundError,
  429: RateLimitError,
};

function parseRetryAfter(header: string | null): number | undefined {
  if (!header) return undefined;
  const seconds = /^\d+$/.test(header) ? Number(header) : (Date.parse(header) - Date.now()) / 1000;
  return Number.isNaN(seconds) ? undefined : Math.max(0, seconds);
}

function parseBody(text: string): Record<string, unknown> {
  try {
    const body: unknown = JSON.parse(text);
    return typeof body === "object" && body !== null ? (body as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

/** A server or proxy may echo the key: it is masked in every field it controls. */
export function errorFromResponse(response: Response, text: string, apiKey: string): EntrepriseError {
  const body = parseBody(text);
  // /v1 nests { error: { code, message, request_id } }; /v2 is flat { error, message, statusCode }.
  const nested = typeof body.error === "object" && body.error !== null;
  const source = (nested ? body.error : { ...body, code: body.error }) as Record<string, unknown>;
  const redact = (value: string) => value.replaceAll(apiKey, "[redacted]");
  const field = (name: string) => (typeof source[name] === "string" ? redact(source[name]) : undefined);
  const headerId = response.headers.get("x-request-id");
  const ErrorClass = ERROR_BY_STATUS[response.status] ?? EntrepriseError;
  return new ErrorClass(field("message") ?? `HTTP ${response.status}`, {
    status: response.status,
    code: field("code") ?? `http_${response.status}`,
    requestId: field("request_id") ?? (headerId === null ? undefined : redact(headerId)),
    retryAfter: parseRetryAfter(response.headers.get("retry-after")),
  });
}
