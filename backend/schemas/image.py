from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class TagBase(BaseModel):
    id: int
    name: str
    type: str
    color: str

class ImageTagResponse(BaseModel):
    tag: TagBase
    source: str
    confidence: float
    
    class Config:
        from_attributes = True

class ImageResponse(BaseModel):
    id: int
    file_path: str
    thumbnail_path: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    created_at: datetime
    tags: List[ImageTagResponse] = []

    class Config:
        from_attributes = True
