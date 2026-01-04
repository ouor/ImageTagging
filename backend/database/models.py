from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Index
from sqlalchemy.orm import relationship
import enum
from datetime import datetime
from backend.database.database import Base

class TagSource(str, enum.Enum):
    MANUAL = "manual"
    MANUAL_NEG = "neg"
    AI = "ai"

class TagType(str, enum.Enum):
    GENERAL = "general"
    CHARACTER = "character"
    CLOTHING = "clothing"
    ARTIST = "artist"
    SERIES = "series"
    META = "meta"

class Image(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    file_path = Column(String, unique=True, nullable=False)
    file_hash = Column(String, unique=True, index=True)
    thumbnail_path = Column(String)
    
    width = Column(Integer)
    height = Column(Integer)
    file_size = Column(Integer)
    created_at = Column(DateTime, default=datetime.now)

    vector_index = Column(Integer, unique=True, nullable=True)

    tags = relationship("ImageTag", back_populates="image", cascade="all, delete-orphan")

class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    type = Column(Enum(TagType), default=TagType.GENERAL)
    color = Column(String, default="#808080")
    
    parent_id = Column(Integer, ForeignKey("tags.id"), nullable=True)
    children = relationship("Tag", backref="parent", remote_side=[id])

    threshold = Column(Float, default=0.8)

    images = relationship("ImageTag", back_populates="tag")

class ImageTag(Base):
    __tablename__ = "image_tags"

    image_id = Column(Integer, ForeignKey("images.id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.id"), primary_key=True)

    source = Column(Enum(TagSource), default=TagSource.AI, index=True)
    confidence = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.now)

    image = relationship("Image", back_populates="tags")
    tag = relationship("Tag", back_populates="images")

# Index for faster lookup
Index("idx_tag_source_conf", ImageTag.tag_id, ImageTag.source, ImageTag.confidence)
