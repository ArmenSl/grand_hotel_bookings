import enum
import os
# Both spellings are bound on purpose. Generated code uses the trailing-
# underscore aliases so a modelled class named List, Optional or DateTime
# cannot shadow them. The PLAIN names are imported too because this file is
# routinely edited afterwards by an LLM, which writes ordinary Python and has
# no reason to know about the aliasing convention; without the plain names
# such edits fail to import:
#
#     Mapped_[Optional[int]]        undefined name 'Optional'
#     mapped_column(DateTime())     undefined name 'DateTime'
#
# so every aliased name below is bound both ways.
from typing import List, Optional, List as List_, Optional as Optional_
from sqlalchemy import (
    create_engine, Enum, UniqueConstraint as _UniqueConstraint, event as _sa_event,
    Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, Interval,
    PickleType, String, Table, Text, Time,
    Column as Column_, ForeignKey as ForeignKey_, Table as Table_,
    Text as Text_, Boolean as Boolean_, String as String_, Date as Date_,
    Time as Time_, DateTime as DateTime_, Float as Float_, Integer as Integer_,
    Interval as Interval_, PickleType as PickleType_,
)
from sqlalchemy.orm import (
    column_property, DeclarativeBase, Mapped, Mapped as Mapped_, mapped_column,
    relationship
)
from datetime import datetime as dt_datetime, time as dt_time, date as dt_date, timedelta as dt_timedelta
from uuid import uuid4 as _uuid4


def _new_str_id() -> str:
    """Server-side surrogate for string primary keys named ``id``.

    A string PK has no autoincrement; without a default every INSERT dies
    on NOT NULL (the id is in nobody's hands: create schemas rightly
    exclude the server-owned ``id``, so the server must mint it).
    """
    return _uuid4().hex


def _configure_sqlite_engine(engine):
    """Enforce declared foreign keys on every SQLite connection."""
    if engine.dialect.name == "sqlite":
        @_sa_event.listens_for(engine, "connect")
        def _enable_foreign_keys(connection, _record):
            previous_autocommit = getattr(connection, "autocommit", None)
            if previous_autocommit is not None:
                connection.autocommit = True
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()
                if previous_autocommit is not None:
                    connection.autocommit = previous_autocommit


class Base(DeclarativeBase):
    pass

# Definitions of Enumerations
class BookingStatus(enum.Enum):
    Cancelled = "Cancelled"
    CheckedIn = "CheckedIn"
    Confirmed = "Confirmed"
    Pending = "Pending"

class RoomType(enum.Enum):
    Double = "Double"
    Single = "Single"
    Suite = "Suite"


# Tables definition for many-to-many relationships

# Tables definition
class Room(Base):
    __tablename__ = "room"
    id: Mapped_[int] = mapped_column(primary_key=True)
    number: Mapped_[str] = mapped_column(String_(100))
    price_per_night: Mapped_[float] = mapped_column(Float_)
    type: Mapped_[RoomType] = mapped_column(Enum(RoomType))
    hotel_id: Mapped_[int] = mapped_column(ForeignKey_("hotel.id"))

class Review(Base):
    __tablename__ = "review"
    id: Mapped_[int] = mapped_column(primary_key=True)
    rating: Mapped_[int] = mapped_column(Integer_)
    comment: Mapped_[str] = mapped_column(String_(100))

class Payment(Base):
    __tablename__ = "payment"
    id: Mapped_[int] = mapped_column(primary_key=True)
    amount: Mapped_[float] = mapped_column(Float_)
    paid_on: Mapped_[dt_date] = mapped_column(Date_)
    booking_id: Mapped_[int] = mapped_column(ForeignKey_("booking.id"))

class Hotel(Base):
    __tablename__ = "hotel"
    id: Mapped_[int] = mapped_column(primary_key=True)
    name: Mapped_[str] = mapped_column(String_(100))
    stars: Mapped_[int] = mapped_column(Integer_)
    town: Mapped_[str] = mapped_column(String_(100))

class Guest(Base):
    __tablename__ = "guest"
    id: Mapped_[int] = mapped_column(primary_key=True)
    name: Mapped_[str] = mapped_column(String_(100))
    phone: Mapped_[str] = mapped_column(String_(100))
    email: Mapped_[str] = mapped_column(String_(100))

class Booking(Base):
    __tablename__ = "booking"
    id: Mapped_[int] = mapped_column(primary_key=True)
    check_in: Mapped_[dt_date] = mapped_column(Date_)
    check_out: Mapped_[dt_date] = mapped_column(Date_)
    status: Mapped_[BookingStatus] = mapped_column(Enum(BookingStatus))
    guest_id: Mapped_[int] = mapped_column(ForeignKey_("guest.id"))
    room_id: Mapped_[int] = mapped_column(ForeignKey_("room.id"))

class Amenity(Base):
    __tablename__ = "amenity"
    id: Mapped_[int] = mapped_column(primary_key=True)
    name: Mapped_[str] = mapped_column(String_(100))
    price: Mapped_[float] = mapped_column(Float_)


#--- Relationships of the room table
Room.bookings: Mapped_[List_["Booking"]] = relationship("Booking", back_populates="room", foreign_keys=[Booking.room_id])

Room.hotel: Mapped_["Hotel"] = relationship("Hotel", back_populates="rooms", uselist=False, foreign_keys=[Room.hotel_id])

#--- Relationships of the payment table

Payment.booking: Mapped_["Booking"] = relationship("Booking", back_populates="payments", uselist=False, foreign_keys=[Payment.booking_id])

#--- Relationships of the hotel table
Hotel.rooms: Mapped_[List_["Room"]] = relationship("Room", back_populates="hotel", foreign_keys=[Room.hotel_id])

#--- Relationships of the guest table
Guest.bookings: Mapped_[List_["Booking"]] = relationship("Booking", back_populates="guest", foreign_keys=[Booking.guest_id])

#--- Relationships of the booking table

Booking.guest: Mapped_["Guest"] = relationship("Guest", back_populates="bookings", uselist=False, foreign_keys=[Booking.guest_id])
Booking.payments: Mapped_[List_["Payment"]] = relationship("Payment", back_populates="booking", foreign_keys=[Payment.booking_id])

Booking.room: Mapped_["Room"] = relationship("Room", back_populates="bookings", uselist=False, foreign_keys=[Booking.room_id])

# Database connection (override the default with the DATABASE_URL environment variable)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/Class_Diagram.db")  # SQLite connection
engine = create_engine(DATABASE_URL)
_configure_sqlite_engine(engine)

if __name__ == "__main__":
    # Create tables in the database only when this module is executed directly,
    # so importing it never touches the database as a side effect.
    if DATABASE_URL.startswith("sqlite"):
        os.makedirs("data", exist_ok=True)  # folder for the default SQLite database
    Base.metadata.create_all(engine, checkfirst=True)