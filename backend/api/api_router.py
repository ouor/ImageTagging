from fastapi import APIRouter
from backend.api.endpoints import library, images, tags

api_router = APIRouter()
api_router.include_router(library.router, prefix="/library", tags=["library"])
api_router.include_router(images.router, prefix="/images", tags=["images"])
api_router.include_router(tags.router, prefix="/tags", tags=["tags"])
