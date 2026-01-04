import os

class Settings:
    PROJECT_NAME: str = "Image Tagger"
    
    # Paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, "data")
    THUMB_DIR = os.path.join(DATA_DIR, "thumbnails")
    DB_PATH = os.path.join(DATA_DIR, "tagger.db")
    VECTOR_PATH = os.path.join(DATA_DIR, "vectors.npy")
    
    # Create dirs if not exist
    def __init__(self):
        os.makedirs(self.DATA_DIR, exist_ok=True)
        os.makedirs(self.THUMB_DIR, exist_ok=True)

settings = Settings()
