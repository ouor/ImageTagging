from pydantic import BaseModel
from typing import Optional

class TagCreate(BaseModel):
    name: str
    color: str = "#42b983"

class TagResponse(BaseModel):
    id: int
    name: str
    type: str # 'binary', etc
    color: str

    class Config:
        from_attributes = True

class TrainRequest(BaseModel):
    tag_id: int

class TagImageRequest(BaseModel):
    image_id: int
    tag_id: int
    is_positive: bool # True = Manual Positive, False = Manual Negative

class TaggedImageDetail(BaseModel):
    image_id: int
    source: str
    confidence: float
    
    class Config:
        from_attributes = True
