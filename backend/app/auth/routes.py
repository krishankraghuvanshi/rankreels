from datetime import UTC, datetime
from typing import Annotated

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import service
from app.auth.schemas import InterestOption, Login, Profile, ProfileUpdate, Register, Tokens
from app.auth.security import access_identity, access_token
from app.db import get_db
from app.models import AuthSession, Interest, User

router = APIRouter()
DB = Annotated[Session, Depends(get_db)]
REFRESH_COOKIE = "reelrank_refresh"
COOKIE_PATH = "/api/v1/auth"
Refresh = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]
bearer = HTTPBearer(auto_error=False)
RATE_LIMIT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], 60) end
return count
"""


def require_origin(request: Request) -> None:
    if request.headers.get("origin") != request.app.state.settings.browser_origin:
        raise HTTPException(403, "Invalid browser origin")


def limit_auth(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    try:
        count = request.app.state.cache.eval(RATE_LIMIT, 1, f"reelrank:auth:{client}")
    except RedisError as exc:
        raise HTTPException(503, "Authentication temporarily unavailable") from exc
    if count > request.app.state.settings.auth_requests_per_minute:
        raise HTTPException(429, "Too many requests", headers={"Retry-After": "60"})


def token_response(
    request: Request,
    response: Response,
    db: Session,
    session: AuthSession,
    refresh: str,
) -> Tokens:
    settings = request.app.state.settings
    token = access_token(settings, session.user_id, session.id)
    max_age = max(0, int((session.expires_at - datetime.now(UTC)).total_seconds()))
    db.commit()
    response.set_cookie(
        REFRESH_COOKIE,
        refresh,
        max_age=max_age,
        path=COOKIE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return Tokens(access_token=token)


@router.post(
    "/auth/register", status_code=201, dependencies=[Depends(require_origin), Depends(limit_auth)]
)
def register(data: Register, request: Request, response: Response, db: DB) -> Tokens:
    session, refresh = service.new_session(
        db, request.app.state.settings, service.register(db, data)
    )
    return token_response(request, response, db, session, refresh)


@router.post("/auth/login", dependencies=[Depends(require_origin), Depends(limit_auth)])
def login(data: Login, request: Request, response: Response, db: DB) -> Tokens:
    session, refresh = service.new_session(db, request.app.state.settings, service.login(db, data))
    return token_response(request, response, db, session, refresh)


@router.post("/auth/refresh", dependencies=[Depends(require_origin), Depends(limit_auth)])
def refresh(request: Request, response: Response, db: DB, cookie: Refresh = None) -> Tokens:
    session, replacement = service.refresh_session(db, cookie)
    return token_response(request, response, db, session, replacement)


@router.post("/auth/logout", status_code=204, dependencies=[Depends(require_origin)])
def logout(request: Request, response: Response, db: DB, cookie: Refresh = None) -> None:
    session = service.session_for_cookie(db, cookie)
    if session:
        session.revoked_at = datetime.now(UTC)
        db.commit()
    response.delete_cookie(
        REFRESH_COOKIE,
        path=COOKIE_PATH,
        secure=request.app.state.settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


def authenticated_user(
    request: Request,
    db: DB,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise service.unauthorized()
    try:
        user_id, session_id = access_identity(request.app.state.settings, credentials.credentials)
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError) as exc:
        raise service.unauthorized() from exc
    user = db.scalar(
        select(User)
        .join(AuthSession, User.id == AuthSession.user_id)
        .where(
            AuthSession.id == session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
            User.id == user_id,
        )
    )
    if user is None:
        raise service.unauthorized()
    return user


CurrentUser = Annotated[User, Depends(authenticated_user)]


@router.get("/me")
def get_profile(user: CurrentUser, db: DB) -> Profile:
    return service.profile(db, user)


@router.put("/me")
def update_profile(data: ProfileUpdate, user: CurrentUser, db: DB) -> Profile:
    return service.update_profile(db, user, data)


@router.get("/interests")
def list_interests(db: DB) -> list[InterestOption]:
    return [
        InterestOption.model_validate(row)
        for row in db.scalars(select(Interest).order_by(Interest.label))
    ]
