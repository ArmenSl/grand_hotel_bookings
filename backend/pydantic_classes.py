from datetime import datetime, date, time
from typing import Any, List, Optional, Union, Set
from enum import Enum
from pydantic import BaseModel, field_validator


############################################
# Enumerations are defined here
############################################

class BookingStatus(Enum):
    Cancelled = "Cancelled"
    CheckedIn = "CheckedIn"
    Confirmed = "Confirmed"
    Pending = "Pending"

class RoomType(Enum):
    Double = "Double"
    Single = "Single"
    Suite = "Suite"

############################################
# Classes are defined here
############################################
class RoomCreate(BaseModel):
    number: str
    price_per_night: float
    type: RoomType
    hotel: int  # N:1 Relationship (mandatory)
    bookings: Optional[List[int]] = None  # 1:N Relationship


class ReviewCreate(BaseModel):
    comment: str
    rating: int


class PaymentCreate(BaseModel):
    amount: float
    paid_on: date
    booking: int  # N:1 Relationship (mandatory)


class HotelCreate(BaseModel):
    name: str
    stars: int
    town: str
    rooms: Optional[List[int]] = None  # 1:N Relationship


class GuestCreate(BaseModel):
    email: str
    name: str
    phone: str
    bookings: Optional[List[int]] = None  # 1:N Relationship


class BookingCreate(BaseModel):
    check_in: date
    check_out: date
    status: BookingStatus
    payments: Optional[List[int]] = None  # 1:N Relationship
    guest: int  # N:1 Relationship (mandatory)
    room: int  # N:1 Relationship (mandatory)


class AmenityCreate(BaseModel):
    name: str
    price: float


