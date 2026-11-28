"""Local credential primitives for a future authenticated device-ingestion flow."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class CredentialMaterial:
    secret: str = field(repr=False)
    digest: str
    prefix: str


def issue_credential_material() -> CredentialMaterial:
    """Create a high-entropy secret and its storage-safe hash; never log the secret."""
    secret = secrets.token_urlsafe(32)
    digest = hashlib.sha256(secret.encode("utf-8")).hexdigest()
    return CredentialMaterial(secret=secret, digest=digest, prefix=secret[:8])


def verify_credential(secret: str, stored_digest: str) -> bool:
    """Compare a candidate device credential without storing or returning plaintext."""
    candidate_digest = hashlib.sha256(secret.encode("utf-8")).hexdigest()
    return hmac.compare_digest(candidate_digest, stored_digest)
