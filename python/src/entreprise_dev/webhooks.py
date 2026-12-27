import hashlib
import hmac
import math
import re
import time


def verify_webhook_signature(
    raw_body: bytes | str, signature_header: str | None, secret: str, *, tolerance_seconds: float = 300
) -> bool:
    """Checks the `x-entreprise-signature` header of a delivery.

    Pass the body as received, before any JSON parsing, and the full signing secret, `whsec_` included.
    `tolerance_seconds` bounds the age, or advance, of the timestamp.
    """
    if not secret:  # anyone can sign with an empty key
        raise ValueError("secret must be the signing secret of the webhook")
    match = re.fullmatch(r"t=([0-9]{1,12}),v1=([0-9a-f]{64})", signature_header or "")
    if not match:
        return False
    timestamp, signature = match.groups()
    if not math.isfinite(tolerance_seconds) or tolerance_seconds < 0:
        return False
    is_recent = abs(time.time() - int(timestamp)) <= tolerance_seconds
    body = raw_body.encode() if isinstance(raw_body, str) else raw_body
    expected = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature) and is_recent
