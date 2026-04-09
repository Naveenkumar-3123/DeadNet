"""
HMAC-SHA256 Security Module.

Every protected request must include:
  - x-signature: HMAC_SHA256(SECRET_KEY, timestamp + request_body)
  - x-timestamp: Unix timestamp (must be within 60s of server time)

No static API tokens. Every request has a unique signature.
"""

import hmac
import hashlib
import time


def generate_signature(secret_key: str, message: str) -> str:
    """Generate HMAC-SHA256 signature for a message."""
    return hmac.new(
        secret_key.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()


def verify_signature(secret_key: str, message: str, signature: str) -> bool:
    """Verify HMAC-SHA256 signature using constant-time comparison."""
    expected = generate_signature(secret_key, message)
    return hmac.compare_digest(expected, signature)


def validate_timestamp(timestamp, window: int = 60) -> bool:
    """Reject requests older than `window` seconds."""
    try:
        return abs(int(time.time()) - int(timestamp)) < window
    except (ValueError, TypeError):
        return False
