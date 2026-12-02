# Pydantic request models (TripIn, ItineraryItem, TravelerIn, InviteRedeemIn, SignupIn, LoginIn). See plan.md §4.
# FastAPI runs these checks before any SQL, and returns a 422 with the message if one fails.
# The database constraints stay in place as a second line of defence.
import re
from datetime import date, time
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_ID = 2**31 - 1  # the largest id a database INTEGER column is sure to hold
DbId = Annotated[int, Field(ge=1, le=MAX_ID)]
MAX_TRIP_DAYS = 365
MIN_DISTINCT_PASSWORD_CHARS = 5

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def no_control_chars(value):
    """Reject characters no one types, like the NUL byte, which Postgres refuses to store."""
    if value is not None and any(ord(ch) < 32 for ch in value):
        raise ValueError("Text can't contain control characters")
    return value


def clean_email(value):
    """Lowercase a valid email address, so one person can't become two accounts."""
    value = value.strip().lower()
    if len(value) > 150 or not EMAIL_PATTERN.match(value):
        raise ValueError("Please enter a valid email address")
    return value


class ItineraryItem(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    activity_id: DbId
    day_number: int = Field(ge=1)
    start_time: time
    end_time: time
    notes: str | None = Field(default=None, max_length=255)

    @field_validator("start_time", "end_time")
    @classmethod
    def whole_minutes_no_timezone(cls, value):
        if value.tzinfo is not None:
            raise ValueError("Times can't include a time zone")
        return value.replace(second=0, microsecond=0)  # stored as 'HH:MM'

    _check_notes = field_validator("notes")(no_control_chars)

    @model_validator(mode="after")
    def check_times(self):
        if self.end_time <= self.start_time:
            raise ValueError(f"Day {self.day_number}: end time must be after start time")
        return self

    def params(self, trip_id):
        """Bind parameters for INSERT INTO TripActivities (times as zero-padded 'HH:MM')."""
        return {
            "trip_id": trip_id,
            "activity_id": self.activity_id,
            "day_number": self.day_number,
            "start_time": self.start_time.strftime("%H:%M"),
            "end_time": self.end_time.strftime("%H:%M"),
            "notes": self.notes or None,
        }


class TravelerIn(BaseModel):
    """A companion on a trip. New ones have no id yet; existing ones keep theirs, so saving
    the form doesn't disconnect someone who has joined."""

    model_config = ConfigDict(str_strip_whitespace=True)

    trip_traveler_id: DbId | None = None
    name: str = Field(min_length=1, max_length=100)

    _check_name = field_validator("name")(no_control_chars)


class InviteRedeemIn(BaseModel):
    code: str = Field(max_length=40)


class SignupIn(BaseModel):
    name: str = Field(max_length=100)
    email: str
    password: str = Field(min_length=10, max_length=128)  # kept exactly as typed, spaces included

    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Please enter your name")
        return no_control_chars(value)

    @field_validator("email")
    @classmethod
    def check_email(cls, value):
        return clean_email(value)

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        if len(set(value.strip())) < MIN_DISTINCT_PASSWORD_CHARS:
            raise ValueError(f"Password needs at least {MIN_DISTINCT_PASSWORD_CHARS} different characters")
        return value


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value):
        return value.strip().lower()  # no format check: a bad email is just a failed login


class TripIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=150)
    destination_id: DbId
    start_date: date
    end_date: date
    budget: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    itinerary: list[ItineraryItem] = []
    travelers: list[TravelerIn] = Field(default=[], max_length=50)  # companions, not the owner
    # The trip's version when the form was loaded. Required when editing (see update_trip).
    version: int | None = Field(default=None, ge=1, le=MAX_ID)

    _check_title = field_validator("title")(no_control_chars)

    @model_validator(mode="after")
    def check_trip(self):
        if self.end_date < self.start_date:
            raise ValueError("End date must be on or after start date")

        num_days = (self.end_date - self.start_date).days + 1
        if num_days > MAX_TRIP_DAYS:
            raise ValueError(f"A trip can't be longer than {MAX_TRIP_DAYS} days")
        for item in self.itinerary:
            if item.day_number > num_days:
                raise ValueError(f"Day {item.day_number} is past the end of a {num_days}-day trip")

        # Two activities on the same day may not overlap (the UNIQUE constraint only
        # catches an identical start time).
        ordered = sorted(self.itinerary, key=lambda i: (i.day_number, i.start_time))
        for prev, cur in zip(ordered, ordered[1:]):
            if prev.day_number == cur.day_number and cur.start_time < prev.end_time:
                raise ValueError(
                    f"Day {cur.day_number}: activities at {prev.start_time:%H:%M} "
                    f"and {cur.start_time:%H:%M} overlap"
                )
        return self

    def params(self):
        """Bind parameters for INSERT/UPDATE on Trips (dates as ISO strings)."""
        return {
            "title": self.title,
            "destination_id": self.destination_id,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "budget": float(self.budget),  # sqlite3 can't bind Decimal
        }
