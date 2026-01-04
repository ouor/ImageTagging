import os
import hashlib
from PIL import Image
from sqlalchemy.orm import Session
from backend.database.models import Image as DBImage
from backend.core.config import settings
from backend.ml.feature_extractor import clip_engine
from backend.database.vector_store import vector_store
import numpy as np

def calculate_hash(file_path, block_size=65536):
    hasher = hashlib.md5()
    with open(file_path, 'rb') as f:
        buf = f.read(block_size)
        while len(buf) > 0:
            hasher.update(buf)
            buf = f.read(block_size)
    return hasher.hexdigest()

def create_thumbnail(image_path, db_id):
    try:
        thumb_filename = f"thumb_{db_id}.jpg"
        thumb_path = os.path.join(settings.THUMB_DIR, thumb_filename)
        
        # If exists, skip
        if os.path.exists(thumb_path):
            return thumb_path

        with Image.open(image_path) as img:
            img.thumbnail((300, 300))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            img.save(thumb_path, "JPEG", quality=80)
        return thumb_path
    except Exception as e:
        print(f"Error creating thumbnail for {image_path}: {e}")
        return None

def scan_directory(directory: str, db: Session):
    valid_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    
    new_images = []
    
    # 1. File Scan & DB Insert (Validation)
    print(f"Scanning {directory}...")
    for root, _, files in os.walk(directory):
        for file in files:
            if os.path.splitext(file)[1].lower() in valid_extensions:
                full_path = os.path.join(root, file)
                
                # Check DB by path first (fast)
                existing = db.query(DBImage).filter(DBImage.file_path == full_path).first()
                if existing:
                    continue
                    
                # Calculate Hash (Deduplication)
                file_hash = calculate_hash(full_path)
                existing_hash = db.query(DBImage).filter(DBImage.file_hash == file_hash).first()
                if existing_hash:
                    # Duplicate found (same content, different path?) - For now, skip or link? 
                    # Let's skip for now to save space.
                    print(f"Duplicate found: {file}")
                    continue
                
                # Get Info
                try:
                    size = os.path.getsize(full_path)
                    with Image.open(full_path) as img:
                        width, height = img.size
                except Exception:
                    continue

                # Insert to DB (Commit later)
                db_img = DBImage(
                    file_path=full_path,
                    file_hash=file_hash,
                    file_size=size,
                    width=width,
                    height=height
                )
                new_images.append(db_img)
                
                # Commit early to get ID for thumbnail? Or commit batch.
                # Need ID for thumbnail.
                db.add(db_img)
                db.commit()
                db.refresh(db_img)
                
                # Create Thumbnail
                thumb_path = create_thumbnail(full_path, db_img.id)
                db_img.thumbnail_path = thumb_path
                db.add(db_img)
    
    db.commit()
    
    # 2. CLIP Feature Extraction (Batch Processing)
    # Filter images that don't have vector_index
    untagged_images = db.query(DBImage).filter(DBImage.vector_index == None).all()
    
    if not untagged_images:
        return {"added": 0}
    
    print(f"Extracting features for {len(untagged_images)} images...")
    
    batch_size = 32 # Adjust based on VRAM
    
    # Pre-calculate start index
    current_vector_count = vector_store.get_count()
    
    for i in range(0, len(untagged_images), batch_size):
        batch = untagged_images[i:i+batch_size]
        pil_images = []
        valid_batch_indices = []
        
        for idx, img_obj in enumerate(batch):
            try:
                pil_images.append(Image.open(img_obj.file_path))
                valid_batch_indices.append(idx)
            except Exception as e:
                print(f"Error open image {img_obj.file_path}: {e}")
        
        if not pil_images:
            continue
            
        features = clip_engine.extract_features(pil_images) # numpy array (B, 512)
        
        # Add to VectorStore
        start_idx = vector_store.add(features) 
        # CAUTION: vector_store.add appends to end. We assume sequential add.
        # But if we have multiple processes, this is dangerous. Sidecar is single process, OK.
        
        # Update DB vector_index
        # features[k] corresponds to batch[valid_batch_indices[k]]
        for k, real_idx in enumerate(valid_batch_indices):
            db_img = batch[real_idx]
            # correct index in global store?
            # vector_store.add returns start index of the newly added block.
            db_img.vector_index = start_idx + k 
            db.add(db_img)
        
        db.commit()
        print(f"Processed batch {i} ~ {i+len(batch)}")

    return {"added": len(untagged_images)}
