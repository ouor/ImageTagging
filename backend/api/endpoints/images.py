from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from typing import List
from backend.database.database import get_db
from backend.database.models import Image as DBImage
from backend.schemas.image import ImageResponse

router = APIRouter()

@router.get("/", response_model=List[ImageResponse])
def get_images(
    skip: int = Query(0, ge=0),
    limit: int = Query(10000, ge=1), # Removed upper limit for now
    db: Session = Depends(get_db)
):
    # joinedload를 사용하여 tags 관계를 즉시 로딩 (Eager Loading)
    images = db.query(DBImage).options(joinedload(DBImage.tags)).order_by(DBImage.id.desc()).offset(skip).limit(limit).all()
    
    return images
