from uuid import UUID
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    EmailStr,
    SecretStr,
    StringConstraints,
    model_validator,
)

from app.core.enums import UserRole


FullName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=150,
    ),
]

Phone = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=20,
    ),
]

EmailAddress = Annotated[
    EmailStr,
    Field(max_length=255),
]

Password = Annotated[
    SecretStr,
    Field(min_length=12, max_length=128),
]


class UserCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    full_name: FullName
    email: EmailAddress
    phone: Phone | None = None
    password: Password

    role: UserRole = UserRole.VIEWER


class UserUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    full_name: FullName | None = None
    email: EmailAddress | None = None
    phone: Phone | None = None
    role: UserRole | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):

        changes = self.model_dump(exclude_unset=True)

        if not changes:
            raise ValueError("No changes provided.")

        for field in (
            "full_name",
            "email",
            "role",
            "is_active",
        ):
            if field in changes and changes[field] is None:
                raise ValueError(f"{field} cannot be null.")

        return self


class UserPasswordReset(BaseModel):

    model_config = ConfigDict(extra="forbid")

    new_password: Password


class UserResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: EmailStr
    phone: str | None

    role: UserRole
    is_active: bool

    created_at: datetime
    updated_at: datetime