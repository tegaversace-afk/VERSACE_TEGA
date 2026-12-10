import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from app.models import EmailVerificationToken


def generate_verification_token():
    raw_token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)

    return raw_token, token_hash, expires_at


def hash_verification_token(raw_token: str) -> str:
    return hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()
