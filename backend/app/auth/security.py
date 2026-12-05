from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.config import Settings

passwords = PasswordHash.recommended()
dummy_password_hash = passwords.hash(token_urlsafe(32))
ISSUER = "reelrank"
AUDIENCE = "reelrank-api"


def digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def access_token(settings: Settings, user_id: UUID, session_id: UUID) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "iss": ISSUER,
            "aud": AUDIENCE,
            "sub": str(user_id),
            "sid": str(session_id),
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_minutes),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def access_identity(settings: Settings, token: str) -> tuple[UUID, UUID]:
    claims = jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=["HS256"],
        issuer=ISSUER,
        audience=AUDIENCE,
        options={"require": ["exp", "iat", "sub", "sid"]},
    )
    return UUID(claims["sub"]), UUID(claims["sid"])
