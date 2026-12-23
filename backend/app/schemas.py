import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Role = Literal["citizen", "officer", "admin"]
DisasterType = Literal["flood", "earthquake", "cyclone", "landslide", "fire", "other"]
Severity = Literal["low", "medium", "high", "critical"]
Status = Literal["reported", "accepted", "in_progress", "resolved"]


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Location(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class Register(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)
    phone_number: str | None = Field(None, max_length=20)

    @field_validator("email")
    @classmethod
    def lowercase(cls, value: str) -> str:
        return value.lower()

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Password is too long")
        return value


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(Output):
    id: uuid.UUID
    full_name: str
    email: str
    role: Role
    phone_number: str | None


class RoleUpdate(BaseModel):
    role: Role


class ReportIn(Location):
    disaster_type: DisasterType
    description: str = Field(min_length=5, max_length=2000)
    severity: Severity


class StatusUpdate(BaseModel):
    status: Status


class ReportOut(Output, Location):
    id: uuid.UUID
    user_id: uuid.UUID
    officer_id: uuid.UUID | None
    disaster_type: DisasterType
    description: str
    severity: Severity
    status: Status
    has_photo: bool
    created_at: datetime


class ShelterIn(Location):
    shelter_name: str = Field(min_length=1, max_length=150)
    address: str = Field(min_length=1, max_length=500)
    capacity: int = Field(gt=0)
    available_capacity: int = Field(ge=0)

    @model_validator(mode="after")
    def space_fits(self):
        if self.available_capacity > self.capacity:
            raise ValueError("Free places cannot be more than the capacity")
        return self


class ShelterOut(Output, Location):
    id: uuid.UUID
    shelter_name: str
    address: str
    capacity: int
    available_capacity: int
    distance_km: float | None = None


class AlertIn(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    message: str = Field(min_length=1, max_length=2000)


class AlertOut(Output):
    id: uuid.UUID
    title: str
    message: str
    created_at: datetime


class Question(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class Answer(BaseModel):
    answer: str
    source: Literal["rules", "llm"]
