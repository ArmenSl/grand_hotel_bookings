from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from pydantic_classes import *
from sql_alchemy import *
from database import get_db
from bal_stdlib import *

router = APIRouter()


@router.get("/room/", response_model=None, tags=["Room"])
def get_all_room(detailed: bool = False, database: Session = Depends(get_db)) -> list:
    # Use detailed=true to get entities with eagerly loaded relationships (for tables with lookup columns)
    if detailed:
        # Eagerly load all relationships to avoid N+1 queries
        query = database.query(Room)
        query = query.options(joinedload(Room.hotel))
        room_list = query.all()

        # Serialize with relationships included
        result = []
        for room_item in room_list:
            item_dict = room_item.__dict__.copy()
            item_dict.pop('_sa_instance_state', None)

            # Add many-to-one relationships (foreign keys for lookup columns)
            if room_item.hotel:
                related_obj = room_item.hotel
                related_dict = related_obj.__dict__.copy()
                related_dict.pop('_sa_instance_state', None)
                item_dict['hotel'] = related_dict
            else:
                item_dict['hotel'] = None

            # Add many-to-many and one-to-many relationship objects (full details)
            booking_list = database.query(Booking).filter(Booking.room_id == room_item.id).all()
            item_dict['bookings'] = []
            for booking_obj in booking_list:
                booking_dict = booking_obj.__dict__.copy()
                booking_dict.pop('_sa_instance_state', None)
                item_dict['bookings'].append(booking_dict)

            result.append(item_dict)
        return result
    else:
        # Default: return flat entities (faster for charts/widgets without lookup columns)
        return database.query(Room).all()


@router.get("/room/count/", response_model=None, tags=["Room"])
def get_count_room(database: Session = Depends(get_db)) -> dict:
    """Get the total count of Room entities"""
    count = database.query(Room).count()
    return {"count": count}


@router.get("/room/paginated/", response_model=None, tags=["Room"])
def get_paginated_room(skip: int = 0, limit: int = 100, detailed: bool = False, database: Session = Depends(get_db)) -> dict:
    """Get paginated list of Room entities"""
    total = database.query(Room).count()
    room_list = database.query(Room).offset(skip).limit(limit).all()
    # By default, return flat entities (for charts/widgets)
    # Use detailed=true to get entities with relationships
    if not detailed:
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "data": room_list
        }

    result = []
    for room_item in room_list:
        bookings_ids = database.query(Booking.id).filter(Booking.room_id == room_item.id).all()
        item_data = {
            "room": room_item,
            "bookings_ids": [x[0] for x in bookings_ids]        }
        result.append(item_data)
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": result
    }
@router.get("/room/search/", response_model=None, tags=["Room"])
def search_room(
    number: str = None,
    price_per_night: float = None,
    database: Session = Depends(get_db)
) -> list:
    """Search Room entities by attributes"""
    query = database.query(Room)

    if number is not None:
        query = query.filter(Room.number.ilike(f"%{number}%"))
    if price_per_night is not None:
        query = query.filter(Room.price_per_night == price_per_night)

    results = query.all()
    return results


@router.get("/room/{room_id}/", response_model=None, tags=["Room"])
async def get_room(room_id: int, database: Session = Depends(get_db)) -> Room:
    db_room = database.query(Room).filter(Room.id == room_id).first()
    if db_room is None:
        raise HTTPException(status_code=404, detail="Room not found")

    bookings_ids = database.query(Booking.id).filter(Booking.room_id == db_room.id).all()
    response_data = {
        "room": db_room,
        "bookings_ids": [x[0] for x in bookings_ids]}
    return response_data



@router.post("/room/", response_model=None, tags=["Room"])
async def create_room(room_data: RoomCreate, database: Session = Depends(get_db)) -> Room:

    if room_data.hotel is not None:
        db_hotel = database.query(Hotel).filter(Hotel.id == room_data.hotel).first()
        if not db_hotel:
            raise HTTPException(status_code=400, detail="Hotel not found")
    else:
        raise HTTPException(status_code=400, detail="Hotel ID is required")

    db_room = Room(
        number=room_data.number,        price_per_night=room_data.price_per_night,        type=room_data.type.name,        hotel_id=room_data.hotel        )

    database.add(db_room)
    database.flush()
    database.refresh(db_room)

    if room_data.bookings:
        # Validate that all Booking IDs exist
        for booking_id in room_data.bookings:
            db_booking = database.query(Booking).filter(Booking.id == booking_id).first()
            if not db_booking:
                raise HTTPException(status_code=400, detail=f"Booking with id {booking_id} not found")

        # Update the related entities with the new foreign key
        database.query(Booking).filter(Booking.id.in_(room_data.bookings)).update(
            {Booking.room_id: db_room.id}, synchronize_session=False
        )
        database.flush()



    bookings_ids = database.query(Booking.id).filter(Booking.room_id == db_room.id).all()
    response_data = {
        "room": db_room,
        "bookings_ids": [x[0] for x in bookings_ids]    }
    database.commit()
    database.refresh(db_room)
    return response_data


@router.post("/room/bulk/", response_model=None, tags=["Room"])
async def bulk_create_room(items: list[RoomCreate], database: Session = Depends(get_db)) -> dict:
    """Create multiple Room entities at once"""
    if any(getattr(item, field, None) for item in items for field in ['bookings']):
        raise HTTPException(status_code=422, detail="Bulk creation of Room with relationships is not supported; use POST /room/ to validate and persist its relationships")
    created_items = []
    errors = []

    for idx, item_data in enumerate(items):
        try:
            # Basic validation for each item
            if not item_data.hotel:
                raise ValueError("Hotel ID is required")

            db_room = Room(
                number=item_data.number,                price_per_night=item_data.price_per_night,                type=item_data.type.name,                hotel_id=item_data.hotel            )
            database.add(db_room)
            database.flush()  # Get ID without committing
            created_items.append(db_room.id)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})

    if errors:
        database.rollback()
        raise HTTPException(status_code=400, detail={"message": "Bulk creation failed", "errors": errors})

    database.commit()
    return {
        "created_count": len(created_items),
        "created_ids": created_items,
        "message": f"Successfully created {len(created_items)} Room entities"
    }


@router.delete("/room/bulk/", response_model=None, tags=["Room"])
async def bulk_delete_room(ids: list[int], database: Session = Depends(get_db)) -> dict:
    """Delete multiple Room entities at once"""
    # Aggregate deletion must account for every related lower bound. Until it
    # shares that validation, use the guarded individual delete endpoint.
    if ids:
        raise HTTPException(status_code=409, detail="Bulk deletion of Room can violate required relationships and is not supported; use the individual DELETE /room/ endpoint")
    deleted_count = 0
    not_found = []

    for item_id in ids:
        db_room = database.query(Room).filter(Room.id == item_id).first()
        if db_room:
            database.delete(db_room)
            deleted_count += 1
        else:
            not_found.append(item_id)

    database.commit()

    return {
        "deleted_count": deleted_count,
        "not_found": not_found,
        "message": f"Successfully deleted {deleted_count} Room entities"
    }

@router.put("/room/{room_id}/", response_model=None, tags=["Room"])
async def update_room(room_id: int, room_data: RoomCreate, database: Session = Depends(get_db)) -> Room:
    db_room = database.query(Room).filter(Room.id == room_id).first()
    if db_room is None:
        raise HTTPException(status_code=404, detail="Room not found")

    setattr(db_room, 'number', room_data.number)
    setattr(db_room, 'price_per_night', room_data.price_per_night)
    setattr(db_room, 'type', room_data.type.name)
    if room_data.hotel is not None:
        db_hotel = database.query(Hotel).filter(Hotel.id == room_data.hotel).first()
        if not db_hotel:
            raise HTTPException(status_code=400, detail="Hotel not found")
        setattr(db_room, 'hotel_id', room_data.hotel)
    if room_data.bookings is not None:
        requested_bookings = set(room_data.bookings)
        current_bookings = {
            getattr(item, 'id')
            for item in database.query(Booking).filter(Booking.room_id == db_room.id).all()
        }
        bookings_to_detach = current_bookings - requested_bookings
        if bookings_to_detach:
            raise HTTPException(status_code=409, detail="Booking " + ", ".join(str(item) for item in sorted(bookings_to_detach)) + " requires a room: reassign it instead of removing it")
        bookings_to_attach = requested_bookings - current_bookings
        for booking_id in bookings_to_attach:
            db_booking = database.query(Booking).filter(Booking.id == booking_id).first()
            if not db_booking:
                raise HTTPException(status_code=400, detail="Booking with id " + str(booking_id) + " not found")
        if bookings_to_attach:
            database.query(Booking).filter(Booking.id.in_(bookings_to_attach)).update(
                {Booking.room_id: db_room.id}, synchronize_session=False
            )
    database.commit()
    database.refresh(db_room)

    bookings_ids = database.query(Booking.id).filter(Booking.room_id == db_room.id).all()
    response_data = {
        "room": db_room,
        "bookings_ids": [x[0] for x in bookings_ids]    }
    return response_data


@router.delete("/room/{room_id}/", response_model=None, tags=["Room"])
async def delete_room(room_id: int, database: Session = Depends(get_db)):
    db_room = database.query(Room).filter(Room.id == room_id).first()
    if db_room is None:
        raise HTTPException(status_code=404, detail="Room not found")
    related_bookings = db_room.bookings
    for related in (list(related_bookings) if isinstance(related_bookings, list) else [item for item in [related_bookings] if item is not None]):
        remaining = 0
        if remaining < 1:
            raise HTTPException(status_code=409, detail="Cannot delete Room " + str(room_id) + ": Booking " + str(getattr(related, 'id')) + " requires at least 1 room")
    # Snapshot the columns before deleting: cascading the association-class
    # links loads relationship collections whose back-references would make
    # the JSON encoder recurse endlessly on the live object.
    deleted_room = {
        attr.key: getattr(db_room, attr.key)
        for attr in db_room.__mapper__.column_attrs
    }
    database.delete(db_room)
    database.commit()
    return deleted_room


@router.get("/room/{room_id}/bookings/", response_model=None, tags=["Room Relationships"])
async def get_bookings_of_room(room_id: int, database: Session = Depends(get_db)):
    """Get all Booking entities related to this Room through bookings"""
    db_room = database.query(Room).filter(Room.id == room_id).first()
    if db_room is None:
        raise HTTPException(status_code=404, detail="Room not found")

    bookings_list = database.query(Booking).filter(Booking.room_id == room_id).all()

    return {
        "room_id": room_id,
        "bookings_count": len(bookings_list),
        "bookings": bookings_list
    }


