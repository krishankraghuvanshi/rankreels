from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.schemas import Login, Profile, ProfileUpdate, Register
from app.auth.security import digest, dummy_password_hash, passwords
from app.config import Settings
from app.models import AuthSession, Interest, User, UserPreference


def unauthorized(message: str = "Authentication required") -> HTTPException:
    return HTTPException(401, message, headers={"WWW-Authenticate": "Bearer"})


def register(db: Session, data: Register) -> User:
    user = db.scalars(
        insert(User)
        .values(
            email=data.email.casefold(),
            display_name=data.display_name,
            password_hash=passwords.hash(data.password),
        )
        .on_conflict_do_nothing(index_elements=[User.email])
        .returning(User)
    ).one_or_none()
    if user is None:
        raise HTTPException(409, "An account already uses this email")
    return user


def login(db: Session, data: Login) -> User:
    user = db.scalar(select(User).where(User.email == data.email.casefold()))
    password_hash = user.password_hash if user else dummy_password_hash
    if not passwords.verify(data.password, password_hash) or user is None:
        raise unauthorized("Invalid email or password")
    return user


def new_session(db: Session, settings: Settings, user: User) -> tuple[AuthSession, str]:
    token = token_urlsafe(32)
    session = AuthSession(
        user_id=user.id,
        refresh_digest=digest(token),
        expires_at=datetime.now(UTC) + timedelta(days=settings.session_days),
    )
    db.add(session)
    db.flush()
    return session, token


def refresh_session(db: Session, token: str | None) -> tuple[AuthSession, str]:
    session = session_for_cookie(db, token)
    if session is None:
        raise unauthorized()
    replacement = token_urlsafe(32)
    session.refresh_digest = digest(replacement)
    return session, replacement


def session_for_cookie(db: Session, token: str | None) -> AuthSession | None:
    if not token or len(token) != 43:
        return None
    return db.scalar(
        select(AuthSession)
        .where(
            AuthSession.refresh_digest == digest(token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
        )
        .with_for_update()
    )


def profile(db: Session, user: User) -> Profile:
    interests = db.scalars(
        select(UserPreference.interest_slug)
        .where(UserPreference.user_id == user.id)
        .order_by(UserPreference.interest_slug)
    ).all()
    return Profile(
        id=user.id, email=user.email, display_name=user.display_name, interests=list(interests)
    )


def update_profile(db: Session, user: User, data: ProfileUpdate) -> Profile:
    interests = set(data.interests)
    known = set(db.scalars(select(Interest.slug).where(Interest.slug.in_(interests))))
    if known != interests:
        raise HTTPException(422, "Select interests from the supported list")
    db.execute(select(User.id).where(User.id == user.id).with_for_update()).scalar_one()
    user.display_name = data.display_name
    db.execute(delete(UserPreference).where(UserPreference.user_id == user.id))
    db.add_all(UserPreference(user_id=user.id, interest_slug=slug) for slug in interests)
    db.commit()
    return profile(db, user)
