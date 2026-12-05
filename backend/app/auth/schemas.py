from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Slug = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{0,31}$")]


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Register(Login):
    password: str = Field(min_length=12, max_length=128)
    display_name: Name


class ProfileUpdate(BaseModel):
    display_name: Name
    interests: list[Slug] = Field(max_length=20)


class Profile(ProfileUpdate):
    id: UUID
    email: EmailStr


class Tokens(BaseModel):
    access_token: str
    token_type: str = "bearer"


class InterestOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    label: str
