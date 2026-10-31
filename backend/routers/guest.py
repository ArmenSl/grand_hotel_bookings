from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from pydantic_classes import *
from sql_alchemy import *
from database import get_db
from bal_stdlib import *

router = APIRouter()


@router.get("/guest/", response_model=None, tags=["Guest"])
def get_all_guest(detailed: bool = False, database: Session = Depends(get_db)) -> list:
    # Use detailed=true to get entities with eagerly loaded relationships (for tables with lookup columns)
    if detailed:
        # Eagerly load all relationships to avoid N+1 queries
        query = database.query(Guest)
        guest_list = query.all()

        # Serialize with relationships included
        result = []
        for guest_item in guest_list:
            item_dict = guest_item.__dict__.copy()
            item_dict.pop('_sa_instance_state', None)

            # Add many-to-one relationships (foreign keys for lookup columns)

            # Add many-to-many and one-to-many relationship objects (full details)
            booking_list = database.query(Booking).filter(Booking.guest_id == guest_item.id).all()
            item_dict['bookings'] = []
            for booking_obj in booking_list:
                booking_dict = booking_obj.__dict__.copy()
                booking_dict.pop('_sa_instance_state', None)
                item_dict['bookings'].append(booking_dict)

            result.append(item_dict)
        return result
    else:
        # Default: return flat entities (faster for charts/widgets without lookup columns)
        return database.query(Guest).all()


@router.get("/guest/count/", response_model=None, tags=["Guest"])
def get_count_guest(database: Session = Depends(get_db)) -> dict:
    """Get the total count of Guest entities"""
    count = database.query(Guest).count()
    return {"count": count}


@router.get("/guest/paginated/", response_model=None, tags=["Guest"])
def get_paginated_guest(skip: int = 0, limit: int = 100, detailed: bool = False, database: Session = Depends(get_db)) -> dict:
    """Get paginated list of Guest entities"""
    total = database.query(Guest).count()
    guest_list = database.query(Guest).offset(skip).limit(limit).all()
    # By default, return flat entities (for charts/widgets)
    # Use detailed=true to get entities with relationships
    if not detailed:
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "data": guest_list
        }

    result = []
    for guest_item in guest_list:
        bookings_ids = database.query(Booking.id).filter(Booking.guest_id == guest_item.id).all()
        item_data = {
            "guest": guest_item,
            "bookings_ids": [x[0] for x in bookings_ids]        }
        result.append(item_data)
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": result
    }
@router.get("/guest/search/", response_model=None, tags=["Guest"])
def search_guest(
    email: str = None,
    name: str = None,
    phone: str = None,
    database: Session = Depends(get_db)
) -> list:
    """Search Guest entities by attributes"""
    query = database.query(Guest)

    if email is not None:
        query = query.filter(Guest.email.ilike(f"%{email}%"))
    if name is not None:
        query = query.filter(Guest.name.ilike(f"%{name}%"))
    if phone is not None:
        query = query.filter(Guest.phone.ilike(f"%{phone}%"))

    results = query.all()
    return results


@router.get("/guest/{guest_id}/", response_model=None, tags=["Guest"])
async def get_guest(guest_id: int, database: Session = Depends(get_db)) -> Guest:
    db_guest = database.query(Guest).filter(Guest.id == guest_id).first()
    if db_guest is None:
        raise HTTPException(status_code=404, detail="Guest not found")

    bookings_ids = database.query(Booking.id).filter(Booking.guest_id == db_guest.id).all()
    response_data = {
        "guest": db_guest,
        "bookings_ids": [x[0] for x in bookings_ids]}
    return response_data



@router.post("/guest/", response_model=None, tags=["Guest"])
async def create_guest(guest_data: GuestCreate, database: Session = Depends(get_db)) -> Guest:


    db_guest = Guest(
        email=guest_data.email,        name=guest_data.name,        phone=guest_data.phone        )

    database.add(db_guest)
    database.flush()
    database.refresh(db_guest)

    if guest_data.bookings:
        # Validate that all Booking IDs exist
        for booking_id in guest_data.bookings:
            db_booking = database.query(Booking).filter(Booking.id == booking_id).first()
            if not db_booking:
                raise HTTPException(status_code=400, detail=f"Booking with id {booking_id} not found")

        # Update the related entities with the new foreign key
        database.query(Booking).filter(Booking.id.in_(guest_data.bookings)).update(
            {Booking.guest_id: db_guest.id}, synchronize_session=False
        )
        database.flush()



    bookings_ids = database.query(Booking.id).filter(Booking.guest_id == db_guest.id).all()
    response_data = {
        "guest": db_guest,
        "bookings_ids": [x[0] for x in bookings_ids]    }
    database.commit()
    database.refresh(db_guest)
    return response_data


@router.post("/guest/bulk/", response_model=None, tags=["Guest"])
async def bulk_create_guest(items: list[GuestCreate], database: Session = Depends(get_db)) -> dict:
    """Create multiple Guest entities at once"""
    if any(getattr(item, field, None) for item in items for field in ['bookings']):
        raise HTTPException(status_code=422, detail="Bulk creation of Guest with relationships is not supported; use POST /guest/ to validate and persist its relationships")
    created_items = []
    errors = []

    for idx, item_data in enumerate(items):
        try:
            # Basic validation for each item

            db_guest = Guest(
                email=item_data.email,                name=item_data.name,                phone=item_data.phone            )
            database.add(db_guest)
            database.flush()  # Get ID without committing
            created_items.append(db_guest.id)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})

    if errors:
        database.rollback()
        raise HTTPException(status_code=400, detail={"message": "Bulk creation failed", "errors": errors})

    database.commit()
    return {
        "created_count": len(created_items),
        "created_ids": created_items,
        "message": f"Successfully created {len(created_items)} Guest entities"
    }


@router.delete("/guest/bulk/", response_model=None, tags=["Guest"])
async def bulk_delete_guest(ids: list[int], database: Session = Depends(get_db)) -> dict:
    """Delete multiple Guest entities at once"""
    # Aggregate deletion must account for every related lower bound. Until it
    # shares that validation, use the guarded individual delete endpoint.
    if ids:
        raise HTTPException(status_code=409, detail="Bulk deletion of Guest can violate required relationships and is not supported; use the individual DELETE /guest/ endpoint")
    deleted_count = 0
    not_found = []

    for item_id in ids:
        db_guest = database.query(Guest).filter(Guest.id == item_id).first()
        if db_guest:
            database.delete(db_guest)
            deleted_count += 1
        else:
            not_found.append(item_id)

    database.commit()

    return {
        "deleted_count": deleted_count,
        "not_found": not_found,
        "message": f"Successfully deleted {deleted_count} Guest entities"
    }

@router.put("/guest/{guest_id}/", response_model=None, tags=["Guest"])
async def update_guest(guest_id: int, guest_data: GuestCreate, database: Session = Depends(get_db)) -> Guest:
    db_guest = database.query(Guest).filter(Guest.id == guest_id).first()
    if db_guest is None:
        raise HTTPException(status_code=404, detail="Guest not found")

    setattr(db_guest, 'email', guest_data.email)
    setattr(db_guest, 'name', guest_data.name)
    setattr(db_guest, 'phone', guest_data.phone)
    if guest_data.bookings is not None:
        requested_bookings = set(guest_data.bookings)
        current_bookings = {
            getattr(item, 'id')
            for item in database.query(Booking).filter(Booking.guest_id == db_guest.id).all()
        }
        bookings_to_detach = current_bookings - requested_bookings
        if bookings_to_detach:
            raise HTTPException(status_code=409, detail="Booking " + ", ".join(str(item) for item in sorted(bookings_to_detach)) + " requires a guest: reassign it instead of removing it")
        bookings_to_attach = requested_bookings - current_bookings
        for booking_id in bookings_to_attach:
            db_booking = database.query(Booking).filter(Booking.id == booking_id).first()
            if not db_booking:
                raise HTTPException(status_code=400, detail="Booking with id " + str(booking_id) + " not found")
        if bookings_to_attach:
            database.query(Booking).filter(Booking.id.in_(bookings_to_attach)).update(
                {Booking.guest_id: db_guest.id}, synchronize_session=False
            )
    database.commit()
    database.refresh(db_guest)

    bookings_ids = database.query(Booking.id).filter(Booking.guest_id == db_guest.id).all()
    response_data = {
        "guest": db_guest,
        "bookings_ids": [x[0] for x in bookings_ids]    }
    return response_data


@router.delete("/guest/{guest_id}/", response_model=None, tags=["Guest"])
async def delete_guest(guest_id: int, database: Session = Depends(get_db)):
    db_guest = database.query(Guest).filter(Guest.id == guest_id).first()
    if db_guest is None:
        raise HTTPException(status_code=404, detail="Guest not found")
    related_bookings = db_guest.bookings
    for related in (list(related_bookings) if isinstance(related_bookings, list) else [item for item in [related_bookings] if item is not None]):
        remaining = 0
        if remaining < 1:
            raise HTTPException(status_code=409, detail="Cannot delete Guest " + str(guest_id) + ": Booking " + str(getattr(related, 'id')) + " requires at least 1 guest")
    # Snapshot the columns before deleting: cascading the association-class
    # links loads relationship collections whose back-references would make
    # the JSON encoder recurse endlessly on the live object.
    deleted_guest = {
        attr.key: getattr(db_guest, attr.key)
        for attr in db_guest.__mapper__.column_attrs
    }
    database.delete(db_guest)
    database.commit()
    return deleted_guest


@router.get("/guest/{guest_id}/bookings/", response_model=None, tags=["Guest Relationships"])
async def get_bookings_of_guest(guest_id: int, database: Session = Depends(get_db)):
    """Get all Booking entities related to this Guest through bookings"""
    db_guest = database.query(Guest).filter(Guest.id == guest_id).first()
    if db_guest is None:
        raise HTTPException(status_code=404, detail="Guest not found")

    bookings_list = database.query(Booking).filter(Booking.guest_id == guest_id).all()

    return {
        "guest_id": guest_id,
        "bookings_count": len(bookings_list),
        "bookings": bookings_list
    }


