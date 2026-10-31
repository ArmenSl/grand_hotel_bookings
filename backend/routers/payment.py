from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from pydantic_classes import *
from sql_alchemy import *
from database import get_db
from bal_stdlib import *

router = APIRouter()


@router.get("/payment/", response_model=None, tags=["Payment"])
def get_all_payment(detailed: bool = False, database: Session = Depends(get_db)) -> list:
    # Use detailed=true to get entities with eagerly loaded relationships (for tables with lookup columns)
    if detailed:
        # Eagerly load all relationships to avoid N+1 queries
        query = database.query(Payment)
        query = query.options(joinedload(Payment.booking))
        payment_list = query.all()

        # Serialize with relationships included
        result = []
        for payment_item in payment_list:
            item_dict = payment_item.__dict__.copy()
            item_dict.pop('_sa_instance_state', None)

            # Add many-to-one relationships (foreign keys for lookup columns)
            if payment_item.booking:
                related_obj = payment_item.booking
                related_dict = related_obj.__dict__.copy()
                related_dict.pop('_sa_instance_state', None)
                item_dict['booking'] = related_dict
            else:
                item_dict['booking'] = None


            result.append(item_dict)
        return result
    else:
        # Default: return flat entities (faster for charts/widgets without lookup columns)
        return database.query(Payment).all()


@router.get("/payment/count/", response_model=None, tags=["Payment"])
def get_count_payment(database: Session = Depends(get_db)) -> dict:
    """Get the total count of Payment entities"""
    count = database.query(Payment).count()
    return {"count": count}


@router.get("/payment/paginated/", response_model=None, tags=["Payment"])
def get_paginated_payment(skip: int = 0, limit: int = 100, detailed: bool = False, database: Session = Depends(get_db)) -> dict:
    """Get paginated list of Payment entities"""
    total = database.query(Payment).count()
    payment_list = database.query(Payment).offset(skip).limit(limit).all()
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": payment_list
    }
@router.get("/payment/search/", response_model=None, tags=["Payment"])
def search_payment(
    amount: float = None,
    database: Session = Depends(get_db)
) -> list:
    """Search Payment entities by attributes"""
    query = database.query(Payment)

    if amount is not None:
        query = query.filter(Payment.amount == amount)

    results = query.all()
    return results


@router.get("/payment/{payment_id}/", response_model=None, tags=["Payment"])
async def get_payment(payment_id: int, database: Session = Depends(get_db)) -> Payment:
    db_payment = database.query(Payment).filter(Payment.id == payment_id).first()
    if db_payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")

    response_data = {
        "payment": db_payment,
}
    return response_data



@router.post("/payment/", response_model=None, tags=["Payment"])
async def create_payment(payment_data: PaymentCreate, database: Session = Depends(get_db)) -> Payment:

    if payment_data.booking is not None:
        db_booking = database.query(Booking).filter(Booking.id == payment_data.booking).first()
        if not db_booking:
            raise HTTPException(status_code=400, detail="Booking not found")
    else:
        raise HTTPException(status_code=400, detail="Booking ID is required")

    db_payment = Payment(
        amount=payment_data.amount,        paid_on=payment_data.paid_on,        booking_id=payment_data.booking        )

    database.add(db_payment)
    database.flush()
    database.refresh(db_payment)




    database.commit()
    database.refresh(db_payment)
    return db_payment


@router.post("/payment/bulk/", response_model=None, tags=["Payment"])
async def bulk_create_payment(items: list[PaymentCreate], database: Session = Depends(get_db)) -> dict:
    """Create multiple Payment entities at once"""
    created_items = []
    errors = []

    for idx, item_data in enumerate(items):
        try:
            # Basic validation for each item
            if not item_data.booking:
                raise ValueError("Booking ID is required")

            db_payment = Payment(
                amount=item_data.amount,                paid_on=item_data.paid_on,                booking_id=item_data.booking            )
            database.add(db_payment)
            database.flush()  # Get ID without committing
            created_items.append(db_payment.id)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})

    if errors:
        database.rollback()
        raise HTTPException(status_code=400, detail={"message": "Bulk creation failed", "errors": errors})

    database.commit()
    return {
        "created_count": len(created_items),
        "created_ids": created_items,
        "message": f"Successfully created {len(created_items)} Payment entities"
    }


@router.delete("/payment/bulk/", response_model=None, tags=["Payment"])
async def bulk_delete_payment(ids: list[int], database: Session = Depends(get_db)) -> dict:
    """Delete multiple Payment entities at once"""
    deleted_count = 0
    not_found = []

    for item_id in ids:
        db_payment = database.query(Payment).filter(Payment.id == item_id).first()
        if db_payment:
            database.delete(db_payment)
            deleted_count += 1
        else:
            not_found.append(item_id)

    database.commit()

    return {
        "deleted_count": deleted_count,
        "not_found": not_found,
        "message": f"Successfully deleted {deleted_count} Payment entities"
    }

@router.put("/payment/{payment_id}/", response_model=None, tags=["Payment"])
async def update_payment(payment_id: int, payment_data: PaymentCreate, database: Session = Depends(get_db)) -> Payment:
    db_payment = database.query(Payment).filter(Payment.id == payment_id).first()
    if db_payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")

    setattr(db_payment, 'amount', payment_data.amount)
    setattr(db_payment, 'paid_on', payment_data.paid_on)
    if payment_data.booking is not None:
        db_booking = database.query(Booking).filter(Booking.id == payment_data.booking).first()
        if not db_booking:
            raise HTTPException(status_code=400, detail="Booking not found")
        setattr(db_payment, 'booking_id', payment_data.booking)
    database.commit()
    database.refresh(db_payment)

    return db_payment


@router.delete("/payment/{payment_id}/", response_model=None, tags=["Payment"])
async def delete_payment(payment_id: int, database: Session = Depends(get_db)):
    db_payment = database.query(Payment).filter(Payment.id == payment_id).first()
    if db_payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    # Snapshot the columns before deleting: cascading the association-class
    # links loads relationship collections whose back-references would make
    # the JSON encoder recurse endlessly on the live object.
    deleted_payment = {
        attr.key: getattr(db_payment, attr.key)
        for attr in db_payment.__mapper__.column_attrs
    }
    database.delete(db_payment)
    database.commit()
    return deleted_payment



