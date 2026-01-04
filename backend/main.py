from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.core.config import settings
from backend.database.database import engine, Base
from backend.api.api_router import api_router

# Initialize DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.PROJECT_NAME)

# CORS Config
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", 
        "http://127.0.0.1:5173", 
        "http://localhost:3000",
        "app://." # For Electron if using custom protocol
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Router
app.include_router(api_router, prefix="/api")

# Static Files (Thumbnails)
app.mount("/static", StaticFiles(directory=settings.THUMB_DIR), name="static")

@app.get("/")
def read_root():
    return {"message": "Image Tagger Backend Running"}

@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "Python is alive (Phase 2 Ready)"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
