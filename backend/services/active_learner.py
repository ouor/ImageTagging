import numpy as np
from sqlalchemy.orm import Session
from backend.database.models import Image as DBImage, Tag, ImageTag, TagSource, TagType
from backend.database.vector_store import VectorStore
from backend.ml.dynamic_classifier import DynamicClassifier

class ActiveLearner:
    def __init__(self, vector_store: VectorStore):
        self.vector_store = vector_store
        self.classifiers = {} # tag_id -> DynamicClassifier

    def _get_classifier(self, tag_id: int) -> DynamicClassifier:
        if tag_id not in self.classifiers:
            self.classifiers[tag_id] = DynamicClassifier()
        return self.classifiers[tag_id]

    def train_tag(self, tag_id: int, db: Session):
        """
        Train a classifier for a specific tag using labeled data from DB.
        """
        # 1. Fetch labeled images (MANUAL positive and MANUAL_NEG negative)
        # Note: We can also use AI tags that were confirmed? For now stick to strict User labels.
        
        pos_tags = db.query(ImageTag).filter(
            ImageTag.tag_id == tag_id,
            ImageTag.source == TagSource.MANUAL
        ).all()

        neg_tags = db.query(ImageTag).filter(
            ImageTag.tag_id == tag_id,
            ImageTag.source == TagSource.MANUAL_NEG
        ).all()

        if not pos_tags or not neg_tags:
            return {"status": "not_enough_data", "pos": len(pos_tags), "neg": len(neg_tags)}

        # 2. Retrieve vectors
        pos_indices = [pt.image.vector_index for pt in pos_tags if pt.image.vector_index is not None]
        neg_indices = [nt.image.vector_index for nt in neg_tags if nt.image.vector_index is not None]

        X_pos = self.vector_store.get_vectors(pos_indices)
        X_neg = self.vector_store.get_vectors(neg_indices)

        # 3. Train
        clf = self._get_classifier(tag_id)
        accuracy = clf.train(X_pos, X_neg)

        # 4. (Optional) Run inference on ALL images and update AI tags
        # This can be heavy, so ideally run in background. 
        # For simplicity in this step, we will do a quick inference on UNTAGGED images or ALL images.
        
        # Let's predict on ALL vectors in store
        # In production with 100k images, we need batching or efficient search.
        # With 8000 images, standard numpy dot product is instant.
        
        all_vectors = self.vector_store.vectors
        if all_vectors is None or len(all_vectors) == 0:
             return {"status": "no_vectors"}

        probs = clf.predict_proba(all_vectors)
        
        # 5. Save AI predictions to DB
        # This part is tricky: do we update ALL rows?
        # Strategy: Only save "high confidence" predictions to avoid bloating DB?
        # Or store top K?
        # For now: Update or Insert ImageTag where confidence > threshold
        
        threshold_positive = 0.5  # Lowered from 0.7 for easier testing
        
        # Get DB images map to map vector_index -> image_id
        # optimise: load (vector_index, id) pairs
        db_images = db.query(DBImage.id, DBImage.vector_index).filter(DBImage.vector_index != None).all()
        idx_to_dbid = {img.vector_index: img.id for img in db_images}
        
        updated_count = 0
        
        # Debug: Print stats
        print(f"[ActiveLearner] Training stats: Pos={len(pos_indices)}, Neg={len(neg_indices)}")
        print(f"[ActiveLearner] Classifier classes: {clf.model.classes_}")
        if len(probs) > 0:
            print(f"[ActiveLearner] Probabilities stats: Max={np.max(probs):.4f}, Mean={np.mean(probs):.4f}, Min={np.min(probs):.4f}")
            # Show top 5 predictions
            top_indices = np.argsort(probs)[-5:][::-1]
            print(f"[ActiveLearner] Top 5 Predictions: {probs[top_indices]}")

        for i, prob in enumerate(probs):
            if prob > threshold_positive:
                if i in idx_to_dbid:
                    img_id = idx_to_dbid[i]
                    
                    # Check if manual tag exists (don't overwrite manual)
                    existing = db.query(ImageTag).filter_by(image_id=img_id, tag_id=tag_id).first()
                    
                    if existing:
                        if existing.source == TagSource.AI:
                            existing.confidence = float(prob)
                            updated_count += 1
                        # if MANUAL or MANUAL_NEG, ignore
                    else:
                        new_tag = ImageTag(
                            image_id=img_id,
                            tag_id=tag_id,
                            source=TagSource.AI,
                            confidence=float(prob)
                        )
                        db.add(new_tag)
                        updated_count += 1
        
        db.commit()
        return {"status": "trained", "accuracy": accuracy, "updated_images": updated_count}

    def get_uncertain_samples(self, tag_id: int, db: Session, limit: int = 20):
        """
        Returns image IDs that the model is most uncertain about (probability closest to 0.5).
        Requires the model to be trained at least once.
        If not trained or no vectors, returns random or empty.
        """
        clf = self._get_classifier(tag_id)
        
        # If model is not fitted, we can't predict uncertainty.
        # Strategy: Try to train quickly if data exists, otherwise return random UNTAGGED images.
        if not hasattr(clf.model, "coef_"):
             # Try quick train
             self.train_tag(tag_id, db)
             if not hasattr(clf.model, "coef_"):
                 return [] # Not enough data
        
        all_vectors = self.vector_store.vectors
        if all_vectors is None:
            return []
            
        probs = clf.predict_proba(all_vectors)
        
        # Calculate uncertainty: closeness to 0.5
        # 0.5 is most uncertain. 0.0 or 1.0 is certain.
        # We want smallest abs(prob - 0.5)
        uncertainty = np.abs(probs - 0.5)
        
        # Get indices of smallest uncertainty values
        uncertain_indices = np.argsort(uncertainty)[:limit]
        
        # Map back to Image IDs
        # This mapping logic assumes vector_index aligns with all_vectors index.
        # We need to filter out images that are ALREADY manually labeled to avoid asking again.
        
        # Optimize: Get only relevant images
        # For prototype: Just map index -> DB ID and return
        
        db_images = db.query(DBImage.id, DBImage.vector_index).filter(DBImage.vector_index.in_(uncertain_indices.tolist())).all()
        
        # Sort them by uncertainty (the DB return order might be random)
        # Create a map id -> probability to return useful info if needed
        # We just return IDs for now.
        
        # To maintain order of "most uncertain", we should map vector_index -> DB ID first
        idx_to_id = {img.vector_index: img.id for img in db_images}
        
        result_ids = []
        for idx in uncertain_indices:
            if idx in idx_to_id:
                result_ids.append(idx_to_id[idx])
                
        return result_ids
