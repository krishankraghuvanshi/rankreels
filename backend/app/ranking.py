from collections import Counter
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.routes import DB, CurrentUser
from app.catalog import Short, by_id, catalog
from app.models import ShortFeedback, UserPreference

ProfileName = Literal["personal", "comparison"]
Action = Literal["save", "skip"]
router = APIRouter(prefix="/feeds")


class FeedbackInput(BaseModel):
    action: Action | None


class Recommendation(Short):
    score: int
    reasons: list[str]


class Decision(BaseModel):
    short: Short
    action: Action


class Feed(BaseModel):
    recommendations: list[Recommendation]
    feedback: list[Decision]


def rank(interests: set[str], actions: dict[str, Action]) -> Feed:
    counts = {"save": Counter(), "skip": Counter()}
    feedback = []
    for short in catalog:
        if action := actions.get(short.id):
            counts[action].update(short.topics)
            feedback.append(Decision(short=short, action=action))

    recommendations = []
    for short in catalog:
        if short.id in actions:
            continue
        score = 0
        reasons = []
        for topic in short.topics:
            if topic in interests:
                score += 2
                reasons.append(f"+2 selected interest · {topic}")
            for action, weight in (("save", 3), ("skip", -2)):
                count = counts[action][topic]
                if count:
                    points = count * weight
                    score += points
                    reasons.append(f"{points:+d} {topic} · {count} {action}(s)")
        recommendations.append(
            Recommendation(
                **short.model_dump(),
                score=score,
                reasons=reasons or ["Discovery · no matching signals yet"],
            )
        )
    recommendations.sort(key=lambda item: -item.score)
    return Feed(recommendations=recommendations, feedback=feedback)


def read_feed(db: Session, user_id: UUID, profile: ProfileName) -> Feed:
    interests = set(
        db.scalars(select(UserPreference.interest_slug).where(UserPreference.user_id == user_id))
    )
    rows = db.execute(
        select(ShortFeedback.short_id, ShortFeedback.action).where(
            ShortFeedback.user_id == user_id, ShortFeedback.profile == profile
        )
    )
    return rank(interests, dict(rows.all()))


@router.get("/{profile}")
def get_feed(profile: ProfileName, user: CurrentUser, db: DB) -> Feed:
    return read_feed(db, user.id, profile)


@router.put("/{profile}/feedback/{short_id}")
def set_feedback(
    profile: ProfileName, short_id: str, data: FeedbackInput, user: CurrentUser, db: DB
) -> Feed:
    if short_id not in by_id:
        raise HTTPException(404, "Unknown Short")
    key = {"user_id": user.id, "profile": profile, "short_id": short_id}
    if data.action is None:
        db.execute(delete(ShortFeedback).filter_by(**key))
    else:
        statement = insert(ShortFeedback).values(**key, action=data.action)
        db.execute(
            statement.on_conflict_do_update(index_elements=list(key), set_={"action": data.action})
        )
    db.commit()
    return read_feed(db, user.id, profile)
