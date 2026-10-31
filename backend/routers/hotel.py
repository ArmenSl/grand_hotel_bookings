from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from pydantic_classes import *
from sql_alchemy import *
from database import get_db
from bal_stdlib import *

router = APIRouter()


@router.get("/hotel/", response_model=None, tags=["Hotel"])
def get_all_hotel(detailed: bool = False, database: Session = Depends(get_db)) -> list:
    # Use detailed=true to get entities with eagerly loaded relationships (for tables with lookup columns)
    if detailed:
        # Eagerly load all relationships to avoid N+1 queries
        query = database.query(Hotel)
        hotel_list = query.all()

        # Serialize with relationships included
        result = []
        for hotel_item in hotel_list:
            item_dict = hotel_item.__dict__.copy()
            item_dict.pop('_sa_instance_state', None)

            # Add many-to-one relationships (foreign keys for lookup columns)

            # Add many-to-many and one-to-many relationship objects (full details)
            room_list = database.query(Room).filter(Room.hotel_id == hotel_item.id).all()
            item_dict['rooms'] = []
            for room_obj in room_list:
                room_dict = room_obj.__dict__.copy()
                room_dict.pop('_sa_instance_state', None)
                item_dict['rooms'].append(room_dict)

            result.append(item_dict)
        return result
    else:
        # Default: return flat entities (faster for charts/widgets without lookup columns)
        return database.query(Hotel).all()


@router.get("/hotel/count/", response_model=None, tags=["Hotel"])
def get_count_hotel(database: Session = Depends(get_db)) -> dict:
    """Get the total count of Hotel entities"""
    count = database.query(Hotel).count()
    return {"count": count}


@router.get("/hotel/paginated/", response_model=None, tags=["Hotel"])
def get_paginated_hotel(skip: int = 0, limit: int = 100, detailed: bool = False, database: Session = Depends(get_db)) -> dict:
    """Get paginated list of Hotel entities"""
    total = database.query(Hotel).count()
    hotel_list = database.query(Hotel).offset(skip).limit(limit).all()
    # By default, return flat entities (for charts/widgets)
    # Use detailed=true to get entities with relationships
    if not detailed:
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "data": hotel_list
        }

    result = []
    for hotel_item in hotel_list:
        rooms_ids = database.query(Room.id).filter(Room.hotel_id == hotel_item.id).all()
        item_data = {
            "hotel": hotel_item,
            "rooms_ids": [x[0] for x in rooms_ids]        }
        result.append(item_data)
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": result
    }
@router.get("/hotel/search/", response_model=None, tags=["Hotel"])
def search_hotel(
    name: str = None,
    stars: int = None,
    town: str = None,
    database: Session = Depends(get_db)
) -> list:
    """Search Hotel entities by attributes"""
    query = database.query(Hotel)

    if name is not None:
        query = query.filter(Hotel.name.ilike(f"%{name}%"))
    if stars is not None:
        query = query.filter(Hotel.stars == stars)
    if town is not None:
        query = query.filter(Hotel.town.ilike(f"%{town}%"))

    results = query.all()
    return results


@router.get("/hotel/{hotel_id}/", response_model=None, tags=["Hotel"])
async def get_hotel(hotel_id: int, database: Session = Depends(get_db)) -> Hotel:
    db_hotel = database.query(Hotel).filter(Hotel.id == hotel_id).first()
    if db_hotel is None:
        raise HTTPException(status_code=404, detail="Hotel not found")

    rooms_ids = database.query(Room.id).filter(Room.hotel_id == db_hotel.id).all()
    response_data = {
        "hotel": db_hotel,
        "rooms_ids": [x[0] for x in rooms_ids]}
    return response_data



@router.post("/hotel/", response_model=None, tags=["Hotel"])
async def create_hotel(hotel_data: HotelCreate, database: Session = Depends(get_db)) -> Hotel:


    db_hotel = Hotel(
        name=hotel_data.name,        stars=hotel_data.stars,        town=hotel_data.town        )

    database.add(db_hotel)
    database.flush()
    database.refresh(db_hotel)

    if hotel_data.rooms:
        # Validate that all Room IDs exist
        for room_id in hotel_data.rooms:
            db_room = database.query(Room).filter(Room.id == room_id).first()
            if not db_room:
                raise HTTPException(status_code=400, detail=f"Room with id {room_id} not found")

        # Update the related entities with the new foreign key
        database.query(Room).filter(Room.id.in_(hotel_data.rooms)).update(
            {Room.hotel_id: db_hotel.id}, synchronize_session=False
        )
        database.flush()



    rooms_ids = database.query(Room.id).filter(Room.hotel_id == db_hotel.id).all()
    response_data = {
        "hotel": db_hotel,
        "rooms_ids": [x[0] for x in rooms_ids]    }
    database.commit()
    database.refresh(db_hotel)
    return response_data


@router.post("/hotel/bulk/", response_model=None, tags=["Hotel"])
async def bulk_create_hotel(items: list[HotelCreate], database: Session = Depends(get_db)) -> dict:
    """Create multiple Hotel entities at once"""
    if any(getattr(item, field, None) for item in items for field in ['rooms']):
        raise HTTPException(status_code=422, detail="Bulk creation of Hotel with relationships is not supported; use POST /hotel/ to validate and persist its relationships")
    created_items = []
    errors = []

    for idx, item_data in enumerate(items):
        try:
            # Basic validation for each item

            db_hotel = Hotel(
                name=item_data.name,                stars=item_data.stars,                town=item_data.town            )
            database.add(db_hotel)
            database.flush()  # Get ID without committing
            created_items.append(db_hotel.id)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})

    if errors:
        database.rollback()
        raise HTTPException(status_code=400, detail={"message": "Bulk creation failed", "errors": errors})

    database.commit()
    return {
        "created_count": len(created_items),
        "created_ids": created_items,
        "message": f"Successfully created {len(created_items)} Hotel entities"
    }


@router.delete("/hotel/bulk/", response_model=None, tags=["Hotel"])
async def bulk_delete_hotel(ids: list[int], database: Session = Depends(get_db)) -> dict:
    """Delete multiple Hotel entities at once"""
    # Aggregate deletion must account for every related lower bound. Until it
    # shares that validation, use the guarded individual delete endpoint.
    if ids:
        raise HTTPException(status_code=409, detail="Bulk deletion of Hotel can violate required relationships and is not supported; use the individual DELETE /hotel/ endpoint")
    deleted_count = 0
    not_found = []

    for item_id in ids:
        db_hotel = database.query(Hotel).filter(Hotel.id == item_id).first()
        if db_hotel:
            database.delete(db_hotel)
            deleted_count += 1
        else:
            not_found.append(item_id)

    database.commit()

    return {
        "deleted_count": deleted_count,
        "not_found": not_found,
        "message": f"Successfully deleted {deleted_count} Hotel entities"
    }

@router.put("/hotel/{hotel_id}/", response_model=None, tags=["Hotel"])
async def update_hotel(hotel_id: int, hotel_data: HotelCreate, database: Session = Depends(get_db)) -> Hotel:
    db_hotel = database.query(Hotel).filter(Hotel.id == hotel_id).first()
    if db_hotel is None:
        raise HTTPException(status_code=404, detail="Hotel not found")

    setattr(db_hotel, 'name', hotel_data.name)
    setattr(db_hotel, 'stars', hotel_data.stars)
    setattr(db_hotel, 'town', hotel_data.town)
    if hotel_data.rooms is not None:
        requested_rooms = set(hotel_data.rooms)
        current_rooms = {
            getattr(item, 'id')
            for item in database.query(Room).filter(Room.hotel_id == db_hotel.id).all()
        }
        rooms_to_detach = current_rooms - requested_rooms
        if rooms_to_detach:
            raise HTTPException(status_code=409, detail="Room " + ", ".join(str(item) for item in sorted(rooms_to_detach)) + " requires a hotel: reassign it instead of removing it")
        rooms_to_attach = requested_rooms - current_rooms
        for room_id in rooms_to_attach:
            db_room = database.query(Room).filter(Room.id == room_id).first()
            if not db_room:
                raise HTTPException(status_code=400, detail="Room with id " + str(room_id) + " not found")
        if rooms_to_attach:
            database.query(Room).filter(Room.id.in_(rooms_to_attach)).update(
                {Room.hotel_id: db_hotel.id}, synchronize_session=False
            )
    database.commit()
    database.refresh(db_hotel)

    rooms_ids = database.query(Room.id).filter(Room.hotel_id == db_hotel.id).all()
    response_data = {
        "hotel": db_hotel,
        "rooms_ids": [x[0] for x in rooms_ids]    }
    return response_data


@router.delete("/hotel/{hotel_id}/", response_model=None, tags=["Hotel"])
async def delete_hotel(hotel_id: int, database: Session = Depends(get_db)):
    db_hotel = database.query(Hotel).filter(Hotel.id == hotel_id).first()
    if db_hotel is None:
        raise HTTPException(status_code=404, detail="Hotel not found")
    related_rooms = db_hotel.rooms
    for related in (list(related_rooms) if isinstance(related_rooms, list) else [item for item in [related_rooms] if item is not None]):
        remaining = 0
        if remaining < 1:
            raise HTTPException(status_code=409, detail="Cannot delete Hotel " + str(hotel_id) + ": Room " + str(getattr(related, 'id')) + " requires at least 1 hotel")
    # Snapshot the columns before deleting: cascading the association-class
    # links loads relationship collections whose back-references would make
    # the JSON encoder recurse endlessly on the live object.
    deleted_hotel = {
        attr.key: getattr(db_hotel, attr.key)
        for attr in db_hotel.__mapper__.column_attrs
    }
    database.delete(db_hotel)
    database.commit()
    return deleted_hotel


@router.get("/hotel/{hotel_id}/rooms/", response_model=None, tags=["Hotel Relationships"])
async def get_rooms_of_hotel(hotel_id: int, database: Session = Depends(get_db)):
    """Get all Room entities related to this Hotel through rooms"""
    db_hotel = database.query(Hotel).filter(Hotel.id == hotel_id).first()
    if db_hotel is None:
        raise HTTPException(status_code=404, detail="Hotel not found")

    rooms_list = database.query(Room).filter(Room.hotel_id == hotel_id).all()

    return {
        "hotel_id": hotel_id,
        "rooms_count": len(rooms_list),
        "rooms": rooms_list
    }


