import { createHmac, timingSafeEqual } from "node:crypto";

export interface VerifyWebhookOptions {
  /** Maximum age, or advance, of the timestamp. Default 300. */
  toleranceSeconds?: number;
}

/**
 * Checks the `x-entreprise-signature` header of a delivery. Pass the body as received, before any JSON parsing,
 * and the full signing secret, `whsec_` included.
 */
export function verifyWebhookSignature(
  rawBody: string | Uint8Array,
  signatureHeader: string | null | undefined,
  secret: string,
  { toleranceSeconds = 300 }: VerifyWebhookOptions = {},
): boolean {
  // Anyone can sign with an empty key.
  if (!secret) throw new TypeError("secret must be the signing secret of the webhook");
  const [, timestamp, signature] = /^t=(\d{1,12}),v1=([0-9a-f]{64})$/.exec(signatureHeader ?? "") ?? [];
  if (!timestamp || !signature) return false;
  if (!Number.isFinite(toleranceSeconds) || toleranceSeconds < 0) return false;
  const isRecent = Math.abs(Date.now() / 1000 - Number(timestamp)) <= toleranceSeconds;
  const expected = createHmac("sha256", secret).update(`${timestamp}.`).update(rawBody).digest();
  return timingSafeEqual(expected, Buffer.from(signature, "hex")) && isRecent;
}
