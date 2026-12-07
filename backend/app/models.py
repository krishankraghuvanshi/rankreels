from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    display_name: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Interest(Base):
    __tablename__ = "interests"

    slug: Mapped[str] = mapped_column(String(32), primary_key=True)
    label: Mapped[str] = mapped_column(String(80))


class UserPreference(Base):
    __tablename__ = "user_preferences"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    interest_slug: Mapped[str] = mapped_column(ForeignKey("interests.slug"), primary_key=True)


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    refresh_digest: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Creator(Base):
    __tablename__ = "creators"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), unique=True
    )
    name: Mapped[str] = mapped_column(String(120))


class VideoCategory(Base):
    __tablename__ = "video_categories"

    slug: Mapped[str] = mapped_column(String(48), primary_key=True)
    label: Mapped[str] = mapped_column(String(80))


class Tag(Base):
    __tablename__ = "tags"

    slug: Mapped[str] = mapped_column(String(48), primary_key=True)


class Video(Base):
    __tablename__ = "videos"
    __table_args__ = (
        CheckConstraint("duration_ms > 0", name="positive_duration"),
        CheckConstraint(
            "moderation_status IN ('pending', 'approved', 'rejected')", name="moderation_status"
        ),
        CheckConstraint("source IN ('admin', 'creator', 'licensed')", name="source"),
        CheckConstraint(
            "(moderation_status = 'approved') = (published_at IS NOT NULL)", name="publication"
        ),
        Index("ix_videos_moderation_published", "moderation_status", "published_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    creator_id: Mapped[UUID] = mapped_column(ForeignKey("creators.id"), index=True)
    category_slug: Mapped[str] = mapped_column(ForeignKey("video_categories.slug"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    duration_ms: Mapped[int]
    media_key: Mapped[str] = mapped_column(Text, unique=True)
    thumbnail_key: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(16))
    source_url: Mapped[str | None] = mapped_column(Text)
    license: Mapped[str] = mapped_column(String(120))
    attribution: Mapped[str] = mapped_column(Text)
    moderation_status: Mapped[str] = mapped_column(String(16), server_default="pending")
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class VideoTag(Base):
    __tablename__ = "video_tags"

    video_id: Mapped[UUID] = mapped_column(
        ForeignKey("videos.id", ondelete="CASCADE"), primary_key=True
    )
    tag_slug: Mapped[str] = mapped_column(ForeignKey("tags.slug"), primary_key=True, index=True)


class ShortFeedback(Base):
    __tablename__ = "short_feedback"
    __table_args__ = (
        CheckConstraint("profile IN ('personal', 'comparison')", name="profile"),
        CheckConstraint("action IN ('save', 'skip')", name="action"),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    profile: Mapped[str] = mapped_column(String(12), primary_key=True)
    short_id: Mapped[str] = mapped_column(String(11), primary_key=True)
    action: Mapped[str] = mapped_column(String(4))
