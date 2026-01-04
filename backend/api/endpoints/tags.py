from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from backend.database.database import get_db
from backend.database.models import Tag, ImageTag, TagSource, TagType, Image as DBImage
from backend.schemas.tag import TagCreate, TagResponse, TagImageRequest, TrainRequest, TaggedImageDetail
from backend.database.vector_store import vector_store # singleton
from backend.services.active_learner import ActiveLearner

router = APIRouter()
learner = ActiveLearner(vector_store)

@router.get("/", response_model=List[TagResponse])
def get_tags(db: Session = Depends(get_db)):
    return db.query(Tag).all()

@router.post("/", response_model=TagResponse)
def create_tag(tag: TagCreate, db: Session = Depends(get_db)):
    existing = db.query(Tag).filter(Tag.name == tag.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Tag already exists")
    
    new_tag = Tag(name=tag.name, color=tag.color, type=TagType.GENERAL)
    db.add(new_tag)
    db.commit()
    db.refresh(new_tag)
    return new_tag

@router.post("/label")
def label_image(request: TagImageRequest, db: Session = Depends(get_db)):
    """
    User manually labels an image as Positive or Negative for a tag.
    This is the 'Active Learning' input.
    """
    # Check if exists
    existing = db.query(ImageTag).filter_by(image_id=request.image_id, tag_id=request.tag_id).first()
    
    source = TagSource.MANUAL if request.is_positive else TagSource.MANUAL_NEG
    confidence = 1.0 if request.is_positive else 0.0
    
    if existing:
        existing.source = source
        existing.confidence = confidence
    else:
        new_tag = ImageTag(
            image_id=request.image_id, 
            tag_id=request.tag_id, 
            source=source, 
            confidence=confidence
        )
        db.add(new_tag)
    
    db.commit()
    return {"status": "labeled", "source": source}

@router.post("/train")
def train_tag(request: TrainRequest, db: Session = Depends(get_db)):
    """
    Trigger training for a specific tag.
    """
    try:
        result = learner.train_tag(request.tag_id, db)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{tag_id}/images", response_model=List[TaggedImageDetail])
def get_tag_images(tag_id: int, db: Session = Depends(get_db)):
    """
    Get all labeled/AI images for a tag.
    """
    return db.query(ImageTag).filter(ImageTag.tag_id == tag_id).all()

from backend.schemas.image import ImageResponse
from sqlalchemy.orm import joinedload

def get_active_learner():
    return learner

@router.get("/uncertain/{tag_id}", response_model=List[ImageResponse])
def get_uncertain_images(
    tag_id: int,
    limit: int = 20,
    db: Session = Depends(get_db),
    learner: ActiveLearner = Depends(get_active_learner)
):
    """
    Get images that the AI is most unsure about (probability closest to 0.5).
    """
    # 1. Get uncertain IDs from learner
    ids = learner.get_uncertain_samples(tag_id, db, limit=limit)
    
    if not ids:
        return []
        
    # 2. Fetch full image objects from DB (preserving order is tricky with SQL IN clause)
    # We fetch all matching images and sort them in Python to match 'ids' order
    images = db.query(DBImage).options(joinedload(DBImage.tags)).filter(DBImage.id.in_(ids)).all()
    
    # Sort images based on the order of 'ids' (which is sorted by uncertainty)
    id_map = {img.id: img for img in images}
    sorted_images = [id_map[id] for id in ids if id in id_map]
    
    return sorted_images

@router.delete("/{tag_id}/ai")
def reset_tag_ai(tag_id: int, db: Session = Depends(get_db)):
    """
    Remove ALL tags (AI + MANUAL) for this tag_id. 
    Full reset of the tag data.
    """
    db.query(ImageTag).filter(
        ImageTag.tag_id == tag_id
        # Removed source filter to delete everything
    ).delete(synchronize_session=False)
    
    db.commit()
    return {"status": "reset_all"}
