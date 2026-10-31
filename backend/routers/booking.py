from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from pydantic_classes import *
from sql_alchemy import *
from database import get_db
from bal_stdlib import *

router = APIRouter()


@router.get("/booking/", response_model=None, tags=["Booking"])
def get_all_booking(detailed: bool = False, database: Session = Depends(get_db)) -> list:
    # Use detailed=true to get entities with eagerly loaded relationships (for tables with lookup columns)
    if detailed:
        # Eagerly load all relationships to avoid N+1 queries
        query = database.query(Booking)
        query = query.options(joinedload(Booking.guest))
        query = query.options(joinedload(Booking.room))
        booking_list = query.all()

        # Serialize with relationships included
        result = []
        for booking_item in booking_list:
            item_dict = booking_item.__dict__.copy()
            item_dict.pop('_sa_instance_state', None)

            # Add many-to-one relationships (foreign keys for lookup columns)
            if booking_item.guest:
                related_obj = booking_item.guest
                related_dict = related_obj.__dict__.copy()
                related_dict.pop('_sa_instance_state', None)
                item_dict['guest'] = related_dict
            else:
                item_dict['guest'] = None
            if booking_item.room:
                related_obj = booking_item.room
                related_dict = related_obj.__dict__.copy()
                related_dict.pop('_sa_instance_state', None)
                item_dict['room'] = related_dict
            else:
                item_dict['room'] = None

            # Add many-to-many and one-to-many relationship objects (full details)
            payment_list = database.query(Payment).filter(Payment.booking_id == booking_item.id).all()
            item_dict['payments'] = []
            for payment_obj in payment_list:
                payment_dict = payment_obj.__dict__.copy()
                payment_dict.pop('_sa_instance_state', None)
                item_dict['payments'].append(payment_dict)

            result.append(item_dict)
        return result
    else:
        # Default: return flat entities (faster for charts/widgets without lookup columns)
        return database.query(Booking).all()


@router.get("/booking/count/", response_model=None, tags=["Booking"])
def get_count_booking(database: Session = Depends(get_db)) -> dict:
    """Get the total count of Booking entities"""
    count = database.query(Booking).count()
    return {"count": count}


@router.get("/booking/paginated/", response_model=None, tags=["Booking"])
def get_paginated_booking(skip: int = 0, limit: int = 100, detailed: bool = False, database: Session = Depends(get_db)) -> dict:
    """Get paginated list of Booking entities"""
    total = database.query(Booking).count()
    booking_list = database.query(Booking).offset(skip).limit(limit).all()
    # By default, return flat entities (for charts/widgets)
    # Use detailed=true to get entities with relationships
    if not detailed:
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "data": booking_list
        }

    result = []
    for booking_item in booking_list:
        payments_ids = database.query(Payment.id).filter(Payment.booking_id == booking_item.id).all()
        item_data = {
            "booking": booking_item,
            "payments_ids": [x[0] for x in payments_ids]        }
        result.append(item_data)
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": result
    }


@router.get("/booking/{booking_id}/", response_model=None, tags=["Booking"])
async def get_booking(booking_id: int, database: Session = Depends(get_db)) -> Booking:
    db_booking = database.query(Booking).filter(Booking.id == booking_id).first()
    if db_booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    payments_ids = database.query(Payment.id).filter(Payment.booking_id == db_booking.id).all()
    response_data = {
        "booking": db_booking,
        "payments_ids": [x[0] for x in payments_ids]}
    return response_data



@router.post("/booking/", response_model=None, tags=["Booking"])
async def create_booking(booking_data: BookingCreate, database: Session = Depends(get_db)) -> Booking:

    if booking_data.guest is not None:
        db_guest = database.query(Guest).filter(Guest.id == booking_data.guest).first()
        if not db_guest:
            raise HTTPException(status_code=400, detail="Guest not found")
    else:
        raise HTTPException(status_code=400, detail="Guest ID is required")
    if booking_data.room is not None:
        db_room = database.query(Room).filter(Room.id == booking_data.room).first()
        if not db_room:
            raise HTTPException(status_code=400, detail="Room not found")
    else:
        raise HTTPException(status_code=400, detail="Room ID is required")

    db_booking = Booking(
        check_in=booking_data.check_in,        check_out=booking_data.check_out,        status=booking_data.status.name,        guest_id=booking_data.guest,        room_id=booking_data.room        )

    database.add(db_booking)
    database.flush()
    database.refresh(db_booking)

    if booking_data.payments:
        # Validate that all Payment IDs exist
        for payment_id in booking_data.payments:
            db_payment = database.query(Payment).filter(Payment.id == payment_id).first()
            if not db_payment:
                raise HTTPException(status_code=400, detail=f"Payment with id {payment_id} not found")

        # Update the related entities with the new foreign key
        database.query(Payment).filter(Payment.id.in_(booking_data.payments)).update(
            {Payment.booking_id: db_booking.id}, synchronize_session=False
        )
        database.flush()



    payments_ids = database.query(Payment.id).filter(Payment.booking_id == db_booking.id).all()
    response_data = {
        "booking": db_booking,
        "payments_ids": [x[0] for x in payments_ids]    }
    database.commit()
    database.refresh(db_booking)
    return response_data


@router.post("/booking/bulk/", response_model=None, tags=["Booking"])
async def bulk_create_booking(items: list[BookingCreate], database: Session = Depends(get_db)) -> dict:
    """Create multiple Booking entities at once"""
    if any(getattr(item, field, None) for item in items for field in ['payments']):
        raise HTTPException(status_code=422, detail="Bulk creation of Booking with relationships is not supported; use POST /booking/ to validate and persist its relationships")
    created_items = []
    errors = []

    for idx, item_data in enumerate(items):
        try:
            # Basic validation for each item
            if not item_data.guest:
                raise ValueError("Guest ID is required")
            if not item_data.room:
                raise ValueError("Room ID is required")

            db_booking = Booking(
                check_in=item_data.check_in,                check_out=item_data.check_out,                status=item_data.status.name,                guest_id=item_data.guest,                room_id=item_data.room            )
            database.add(db_booking)
            database.flush()  # Get ID without committing
            created_items.append(db_booking.id)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})

    if errors:
        database.rollback()
        raise HTTPException(status_code=400, detail={"message": "Bulk creation failed", "errors": errors})

    database.commit()
    return {
        "created_count": len(created_items),
        "created_ids": created_items,
        "message": f"Successfully created {len(created_items)} Booking entities"
    }


@router.delete("/booking/bulk/", response_model=None, tags=["Booking"])
async def bulk_delete_booking(ids: list[int], database: Session = Depends(get_db)) -> dict:
    """Delete multiple Booking entities at once"""
    # Aggregate deletion must account for every related lower bound. Until it
    # shares that validation, use the guarded individual delete endpoint.
    if ids:
        raise HTTPException(status_code=409, detail="Bulk deletion of Booking can violate required relationships and is not supported; use the individual DELETE /booking/ endpoint")
    deleted_count = 0
    not_found = []

    for item_id in ids:
        db_booking = database.query(Booking).filter(Booking.id == item_id).first()
        if db_booking:
            database.delete(db_booking)
            deleted_count += 1
        else:
            not_found.append(item_id)

    database.commit()

    return {
        "deleted_count": deleted_count,
        "not_found": not_found,
        "message": f"Successfully deleted {deleted_count} Booking entities"
    }

@router.put("/booking/{booking_id}/", response_model=None, tags=["Booking"])
async def update_booking(booking_id: int, booking_data: BookingCreate, database: Session = Depends(get_db)) -> Booking:
    db_booking = database.query(Booking).filter(Booking.id == booking_id).first()
    if db_booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    setattr(db_booking, 'check_in', booking_data.check_in)
    setattr(db_booking, 'check_out', booking_data.check_out)
    setattr(db_booking, 'status', booking_data.status.name)
    if booking_data.guest is not None:
        db_guest = database.query(Guest).filter(Guest.id == booking_data.guest).first()
        if not db_guest:
            raise HTTPException(status_code=400, detail="Guest not found")
        setattr(db_booking, 'guest_id', booking_data.guest)
    if booking_data.room is not None:
        db_room = database.query(Room).filter(Room.id == booking_data.room).first()
        if not db_room:
            raise HTTPException(status_code=400, detail="Room not found")
        setattr(db_booking, 'room_id', booking_data.room)
    if booking_data.payments is not None:
        requested_payments = set(booking_data.payments)
        current_payments = {
            getattr(item, 'id')
            for item in database.query(Payment).filter(Payment.booking_id == db_booking.id).all()
        }
        payments_to_detach = current_payments - requested_payments
        if payments_to_detach:
            raise HTTPException(status_code=409, detail="Payment " + ", ".join(str(item) for item in sorted(payments_to_detach)) + " requires a booking: reassign it instead of removing it")
        payments_to_attach = requested_payments - current_payments
        for payment_id in payments_to_attach:
            db_payment = database.query(Payment).filter(Payment.id == payment_id).first()
            if not db_payment:
                raise HTTPException(status_code=400, detail="Payment with id " + str(payment_id) + " not found")
        if payments_to_attach:
            database.query(Payment).filter(Payment.id.in_(payments_to_attach)).update(
                {Payment.booking_id: db_booking.id}, synchronize_session=False
            )
    database.commit()
    database.refresh(db_booking)

    payments_ids = database.query(Payment.id).filter(Payment.booking_id == db_booking.id).all()
    response_data = {
        "booking": db_booking,
        "payments_ids": [x[0] for x in payments_ids]    }
    return response_data


@router.delete("/booking/{booking_id}/", response_model=None, tags=["Booking"])
async def delete_booking(booking_id: int, database: Session = Depends(get_db)):
    db_booking = database.query(Booking).filter(Booking.id == booking_id).first()
    if db_booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    related_payments = db_booking.payments
    for related in (list(related_payments) if isinstance(related_payments, list) else [item for item in [related_payments] if item is not None]):
        remaining = 0
        if remaining < 1:
            raise HTTPException(status_code=409, detail="Cannot delete Booking " + str(booking_id) + ": Payment " + str(getattr(related, 'id')) + " requires at least 1 booking")
    # Snapshot the columns before deleting: cascading the association-class
    # links loads relationship collections whose back-references would make
    # the JSON encoder recurse endlessly on the live object.
    deleted_booking = {
        attr.key: getattr(db_booking, attr.key)
        for attr in db_booking.__mapper__.column_attrs
    }
    database.delete(db_booking)
    database.commit()
    return deleted_booking


@router.get("/booking/{booking_id}/payments/", response_model=None, tags=["Booking Relationships"])
async def get_payments_of_booking(booking_id: int, database: Session = Depends(get_db)):
    """Get all Payment entities related to this Booking through payments"""
    db_booking = database.query(Booking).filter(Booking.id == booking_id).first()
    if db_booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    payments_list = database.query(Payment).filter(Payment.booking_id == booking_id).all()

    return {
        "booking_id": booking_id,
        "payments_count": len(payments_list),
        "payments": payments_list
    }


