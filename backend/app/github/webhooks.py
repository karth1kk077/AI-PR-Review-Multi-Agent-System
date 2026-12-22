import hashlib
import hmac

REVIEW_ACTIONS = {"opened", "synchronize", "reopened", "ready_for_review"}
MAX_BODY_BYTES = 1_048_576


def valid_signature(secret: str, signature: str, body: bytes) -> bool:
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
