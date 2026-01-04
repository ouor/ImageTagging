import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModel

class FeatureExtractionEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(FeatureExtractionEngine, cls).__new__(cls)
            cls._instance.model = None
            cls._instance.processor = None
            cls._instance.device = "cuda" if torch.cuda.is_available() else "cpu"
            # User requested model. Note: If this fails, consider 'facebook/dinov2-large'
            cls._instance.model_id = "facebook/dinov3-vitl16-pretrain-lvd1689m" 
        return cls._instance

    def load_model(self):
        if self.model is None:
            print(f"Loading Model {self.model_id} on {self.device}...")
            try:
                self.processor = AutoImageProcessor.from_pretrained(self.model_id)
                self.model = AutoModel.from_pretrained(self.model_id).to(self.device)
            except OSError:
                print(f"Warning: Model {self.model_id} not found. Falling back to 'facebook/dinov2-large'")
                self.model_id = "facebook/dinov2-large"
                self.processor = AutoImageProcessor.from_pretrained(self.model_id)
                self.model = AutoModel.from_pretrained(self.model_id).to(self.device)
                
            print("Feature Extraction Model Loaded.")
    
    def extract_features(self, images: list[Image.Image]):
        if self.model is None:
            self.load_model()
        
        inputs = self.processor(images=images, return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            
            # Extract features based on model architecture
            if hasattr(outputs, "last_hidden_state"):
                 # DINOv2 / ViT: Use CLS token (first token) for best global representation
                embeddings = outputs.last_hidden_state[:, 0, :]
            elif hasattr(outputs, "pooler_output"):
                embeddings = outputs.pooler_output
            else:
                # Fallback: Mean pooling
                embeddings = outputs[0].mean(dim=1)
        
        # Normalize embeddings (Important for cosine similarity / linear classifier)
        embeddings = embeddings / embeddings.norm(p=2, dim=-1, keepdim=True)
        return embeddings.cpu().numpy()

# Export singleton instance with same name as before to avoid breaking imports
# But 'clip_engine' name is misleading now. 
# We should update references, but for compatibility let's keep the variable name or alias it.
feature_engine = FeatureExtractionEngine()
clip_engine = feature_engine 
