"""Create accounts and catalog"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    interests = op.create_table(
        "interests",
        sa.Column("slug", sa.String(length=32), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=False),
        sa.PrimaryKeyConstraint("slug", name=op.f("pk_interests")),
    )
    op.create_table(
        "tags",
        sa.Column("slug", sa.String(length=48), nullable=False),
        sa.PrimaryKeyConstraint("slug", name=op.f("pk_tags")),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("display_name", sa.String(length=80), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    categories = op.create_table(
        "video_categories",
        sa.Column("slug", sa.String(length=48), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=False),
        sa.PrimaryKeyConstraint("slug", name=op.f("pk_video_categories")),
    )
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("refresh_digest", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_auth_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_sessions")),
        sa.UniqueConstraint("refresh_digest", name=op.f("uq_auth_sessions_refresh_digest")),
    )
    op.create_index(
        op.f("ix_auth_sessions_expires_at"), "auth_sessions", ["expires_at"], unique=False
    )
    op.create_index(op.f("ix_auth_sessions_user_id"), "auth_sessions", ["user_id"], unique=False)
    op.create_table(
        "creators",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_creators_user_id_users"), ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_creators")),
        sa.UniqueConstraint("user_id", name=op.f("uq_creators_user_id")),
    )
    op.create_table(
        "user_preferences",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("interest_slug", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(
            ["interest_slug"],
            ["interests.slug"],
            name=op.f("fk_user_preferences_interest_slug_interests"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_preferences_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "interest_slug", name=op.f("pk_user_preferences")),
    )
    op.create_table(
        "videos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("creator_id", sa.Uuid(), nullable=False),
        sa.Column("category_slug", sa.String(length=48), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("media_key", sa.Text(), nullable=False),
        sa.Column("thumbnail_key", sa.Text(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("license", sa.String(length=120), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column(
            "moderation_status", sa.String(length=16), server_default="pending", nullable=False
        ),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(moderation_status = 'approved') = (published_at IS NOT NULL)",
            name=op.f("ck_videos_publication"),
        ),
        sa.CheckConstraint(
            "moderation_status IN ('pending', 'approved', 'rejected')",
            name=op.f("ck_videos_moderation_status"),
        ),
        sa.CheckConstraint(
            "source IN ('admin', 'creator', 'licensed')", name=op.f("ck_videos_source")
        ),
        sa.CheckConstraint("duration_ms > 0", name=op.f("ck_videos_positive_duration")),
        sa.ForeignKeyConstraint(
            ["category_slug"],
            ["video_categories.slug"],
            name=op.f("fk_videos_category_slug_video_categories"),
        ),
        sa.ForeignKeyConstraint(
            ["creator_id"], ["creators.id"], name=op.f("fk_videos_creator_id_creators")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_videos")),
        sa.UniqueConstraint("media_key", name=op.f("uq_videos_media_key")),
    )
    op.create_index(op.f("ix_videos_category_slug"), "videos", ["category_slug"], unique=False)
    op.create_index(op.f("ix_videos_creator_id"), "videos", ["creator_id"], unique=False)
    op.create_index(
        "ix_videos_moderation_published",
        "videos",
        ["moderation_status", "published_at", "id"],
        unique=False,
    )
    op.create_table(
        "video_tags",
        sa.Column("video_id", sa.Uuid(), nullable=False),
        sa.Column("tag_slug", sa.String(length=48), nullable=False),
        sa.ForeignKeyConstraint(
            ["tag_slug"], ["tags.slug"], name=op.f("fk_video_tags_tag_slug_tags")
        ),
        sa.ForeignKeyConstraint(
            ["video_id"],
            ["videos.id"],
            name=op.f("fk_video_tags_video_id_videos"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("video_id", "tag_slug", name=op.f("pk_video_tags")),
    )
    op.create_index(op.f("ix_video_tags_tag_slug"), "video_tags", ["tag_slug"], unique=False)

    topics = [
        {"slug": "ai", "label": "AI"},
        {"slug": "comedy", "label": "Comedy"},
        {"slug": "finance", "label": "Finance"},
        {"slug": "fitness", "label": "Fitness"},
        {"slug": "gaming", "label": "Gaming"},
        {"slug": "programming", "label": "Programming"},
        {"slug": "sports", "label": "Sports"},
        {"slug": "technology", "label": "Technology"},
        {"slug": "travel", "label": "Travel"},
    ]
    op.bulk_insert(interests, topics)
    op.bulk_insert(categories, topics)


def downgrade() -> None:
    op.drop_index(op.f("ix_video_tags_tag_slug"), table_name="video_tags")
    op.drop_table("video_tags")
    op.drop_index("ix_videos_moderation_published", table_name="videos")
    op.drop_index(op.f("ix_videos_creator_id"), table_name="videos")
    op.drop_index(op.f("ix_videos_category_slug"), table_name="videos")
    op.drop_table("videos")
    op.drop_table("user_preferences")
    op.drop_table("creators")
    op.drop_index(op.f("ix_auth_sessions_user_id"), table_name="auth_sessions")
    op.drop_index(op.f("ix_auth_sessions_expires_at"), table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_table("video_categories")
    op.drop_table("users")
    op.drop_table("tags")
    op.drop_table("interests")
