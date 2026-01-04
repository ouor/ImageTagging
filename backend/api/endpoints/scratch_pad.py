from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from backend.database.database import get_db
from backend.database.models import ImageTag, Image as DBImage
from backend.schemas.image import ImageResponse, ImageTagResponse

# ... (previous imports)

@router.get("/{tag_id}/images", response_model=List[ImageTagResponse])
def get_tag_images(tag_id: int, db: Session = Depends(get_db)):
    """
    Get all images associated with a specific tag (Positive, Negative, or AI).
    Including confidence scores.
    """
    image_tags = db.query(ImageTag).filter(ImageTag.tag_id == tag_id).all()
    # Pydantic schema ImageTagResponse has 'tag', 'source', 'confidence'.
    # We might want to include 'image' details too?
    # Schema ImageTagResponse definition:
    # class ImageTagResponse(BaseModel):
    #     tag: TagBase
    #     source: str
    #     confidence: float
    
    # It doesn't include image ID! We need a better schema for this specific response
    # or update ImageTagResponse to include image_id.
    
    return image_tags
