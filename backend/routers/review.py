from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from pydantic_classes import *
from sql_alchemy import *
from database import get_db
from bal_stdlib import *

router = APIRouter()


@router.get("/review/", response_model=None, tags=["Review"])
def get_all_review(detailed: bool = False, database: Session = Depends(get_db)) -> list:
    return database.query(Review).all()


@router.get("/review/count/", response_model=None, tags=["Review"])
def get_count_review(database: Session = Depends(get_db)) -> dict:
    """Get the total count of Review entities"""
    count = database.query(Review).count()
    return {"count": count}


@router.get("/review/paginated/", response_model=None, tags=["Review"])
def get_paginated_review(skip: int = 0, limit: int = 100, detailed: bool = False, database: Session = Depends(get_db)) -> dict:
    """Get paginated list of Review entities"""
    total = database.query(Review).count()
    review_list = database.query(Review).offset(skip).limit(limit).all()
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": review_list
    }
@router.get("/review/search/", response_model=None, tags=["Review"])
def search_review(
    comment: str = None,
    rating: int = None,
    database: Session = Depends(get_db)
) -> list:
    """Search Review entities by attributes"""
    query = database.query(Review)

    if comment is not None:
        query = query.filter(Review.comment.ilike(f"%{comment}%"))
    if rating is not None:
        query = query.filter(Review.rating == rating)

    results = query.all()
    return results


@router.get("/review/{review_id}/", response_model=None, tags=["Review"])
async def get_review(review_id: int, database: Session = Depends(get_db)) -> Review:
    db_review = database.query(Review).filter(Review.id == review_id).first()
    if db_review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    response_data = {
        "review": db_review,
}
    return response_data



@router.post("/review/", response_model=None, tags=["Review"])
async def create_review(review_data: ReviewCreate, database: Session = Depends(get_db)) -> Review:


    db_review = Review(
        comment=review_data.comment,        rating=review_data.rating        )

    database.add(db_review)
    database.flush()
    database.refresh(db_review)




    database.commit()
    database.refresh(db_review)
    return db_review


@router.post("/review/bulk/", response_model=None, tags=["Review"])
async def bulk_create_review(items: list[ReviewCreate], database: Session = Depends(get_db)) -> dict:
    """Create multiple Review entities at once"""
    created_items = []
    errors = []

    for idx, item_data in enumerate(items):
        try:
            # Basic validation for each item

            db_review = Review(
                comment=item_data.comment,                rating=item_data.rating            )
            database.add(db_review)
            database.flush()  # Get ID without committing
            created_items.append(db_review.id)
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})

    if errors:
        database.rollback()
        raise HTTPException(status_code=400, detail={"message": "Bulk creation failed", "errors": errors})

    database.commit()
    return {
        "created_count": len(created_items),
        "created_ids": created_items,
        "message": f"Successfully created {len(created_items)} Review entities"
    }


@router.delete("/review/bulk/", response_model=None, tags=["Review"])
async def bulk_delete_review(ids: list[int], database: Session = Depends(get_db)) -> dict:
    """Delete multiple Review entities at once"""
    deleted_count = 0
    not_found = []

    for item_id in ids:
        db_review = database.query(Review).filter(Review.id == item_id).first()
        if db_review:
            database.delete(db_review)
            deleted_count += 1
        else:
            not_found.append(item_id)

    database.commit()

    return {
        "deleted_count": deleted_count,
        "not_found": not_found,
        "message": f"Successfully deleted {deleted_count} Review entities"
    }

@router.put("/review/{review_id}/", response_model=None, tags=["Review"])
async def update_review(review_id: int, review_data: ReviewCreate, database: Session = Depends(get_db)) -> Review:
    db_review = database.query(Review).filter(Review.id == review_id).first()
    if db_review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    setattr(db_review, 'comment', review_data.comment)
    setattr(db_review, 'rating', review_data.rating)
    database.commit()
    database.refresh(db_review)

    return db_review


@router.delete("/review/{review_id}/", response_model=None, tags=["Review"])
async def delete_review(review_id: int, database: Session = Depends(get_db)):
    db_review = database.query(Review).filter(Review.id == review_id).first()
    if db_review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    # Snapshot the columns before deleting: cascading the association-class
    # links loads relationship collections whose back-references would make
    # the JSON encoder recurse endlessly on the live object.
    deleted_review = {
        attr.key: getattr(db_review, attr.key)
        for attr in db_review.__mapper__.column_attrs
    }
    database.delete(db_review)
    database.commit()
    return deleted_review



