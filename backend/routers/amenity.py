from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from pydantic_classes import *
from sql_alchemy import *
from database import get_db
from bal_stdlib import *

router = APIRouter()


@router.get("/amenity/", response_model=None, tags=["Amenity"])
def get_all_amenity(detailed: bool = False, database: Session = Depends(get_db)) -> list:
    return database.query(Amenity).all()


@router.get("/amenity/count/", response_model=None, tags=["Amenity"])
def get_count_amenity(database: Session = Depends(get_db)) -> dict:
    """Get the total count of Amenity entities"""
    count = database.query(Amenity).count()
    return {"count": count}


@router.get("/amenity/paginated/", response_model=None, tags=["Amenity"])
def get_paginated_amenity(skip: int = 0, limit: int = 100, detailed: bool = False, database: Session = Depends(get_db)) -> dict:
    """Get paginated list of Amenity entities"""
    total = database.query(Amenity).count()
    amenity_list = database.query(Amenity).offset(skip).limit(limit).all()
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": amenity_list
    }
@router.get("/amenity/search/", response_model=None, tags=["Amenity"])
def search_amenity(
    name: str = None,
    price: float = None,
    database: Session = Depends(get_db)
) -> list:
    """Search Amenity entities by attributes"""
    query = database.query(Amenity)

    if name is not None:
        query = query.filter(Amenity.name.ilike(f"%{name}%"))
    if price is not None:
        query = query.filter(Amenity.price == price)

    results = query.all()
    return results


@router.get("/amenity/{amenity_id}/", response_model=None, tags=["Amenity"])
async def get_amenity(amenity_id: int, database: Session = Depends(get_db)) -> Amenity:
    db_amenity = database.query(Amenity).filter(Amenity.id == amenity_id).first()
    if db_amenity is None:
        raise HTTPException(status_code=404, detail="Amenity not found")

    response_data = {
        "amenity": db_amenity,
}
    return response_data



@router.post("/amenity/", response_model=None, tags=["Amenity"])
async def create_amenity(amenity_data: AmenityCreate, database: Session = Depends(get_db)) -> Amenity:


    db_amenity = Amenity(
        name=amenity_data.name,        price=amenity_data.price        )

    database.add(db_amenity)
    database.flush()
    database.refresh(db_amenity)




    database.commit()
    database.refresh(db_amenity)
    return db_amenity


@router.post("/amenity/bulk/", response_model=None, tags=["Amenity"])
async def bulk_create_amenity(items: list[AmenityCreate], database: Session = Depends(get_db)) -> dict:
    """Create multiple Amenity entities at once"""
    created_items = []
    errors = []

    for idx, item_data in enumerate(items):
        try:
            # Basic validation for each item

            db_amenity = Amenity(
                name=item_data.name,                price=item_data.price            )
            database.add(db_amenity)
            database.flush()  # Get ID without committing
            created_items.append(db_amenity.id)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})

    if errors:
        database.rollback()
        raise HTTPException(status_code=400, detail={"message": "Bulk creation failed", "errors": errors})

    database.commit()
    return {
        "created_count": len(created_items),
        "created_ids": created_items,
        "message": f"Successfully created {len(created_items)} Amenity entities"
    }


@router.delete("/amenity/bulk/", response_model=None, tags=["Amenity"])
async def bulk_delete_amenity(ids: list[int], database: Session = Depends(get_db)) -> dict:
    """Delete multiple Amenity entities at once"""
    deleted_count = 0
    not_found = []

    for item_id in ids:
        db_amenity = database.query(Amenity).filter(Amenity.id == item_id).first()
        if db_amenity:
            database.delete(db_amenity)
            deleted_count += 1
        else:
            not_found.append(item_id)

    database.commit()

    return {
        "deleted_count": deleted_count,
        "not_found": not_found,
        "message": f"Successfully deleted {deleted_count} Amenity entities"
    }

@router.put("/amenity/{amenity_id}/", response_model=None, tags=["Amenity"])
async def update_amenity(amenity_id: int, amenity_data: AmenityCreate, database: Session = Depends(get_db)) -> Amenity:
    db_amenity = database.query(Amenity).filter(Amenity.id == amenity_id).first()
    if db_amenity is None:
        raise HTTPException(status_code=404, detail="Amenity not found")

    setattr(db_amenity, 'name', amenity_data.name)
    setattr(db_amenity, 'price', amenity_data.price)
    database.commit()
    database.refresh(db_amenity)

    return db_amenity


@router.delete("/amenity/{amenity_id}/", response_model=None, tags=["Amenity"])
async def delete_amenity(amenity_id: int, database: Session = Depends(get_db)):
    db_amenity = database.query(Amenity).filter(Amenity.id == amenity_id).first()
    if db_amenity is None:
        raise HTTPException(status_code=404, detail="Amenity not found")
    # Snapshot the columns before deleting: cascading the association-class
    # links loads relationship collections whose back-references would make
    # the JSON encoder recurse endlessly on the live object.
    deleted_amenity = {
        attr.key: getattr(db_amenity, attr.key)
        for attr in db_amenity.__mapper__.column_attrs
    }
    database.delete(db_amenity)
    database.commit()
    return deleted_amenity



