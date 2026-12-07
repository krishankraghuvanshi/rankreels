import json
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, TypeAdapter


class Short(BaseModel):
    id: str
    title: str
    creator: str
    topics: list[str]


catalog = TypeAdapter(list[Short]).validate_python(
    json.loads(Path(__file__).with_name("shorts.json").read_text())
)
by_id = {short.id: short for short in catalog}
router = APIRouter()


@router.get("/shorts")
def list_shorts() -> list[Short]:
    return catalog
