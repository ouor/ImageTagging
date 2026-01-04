from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.database.database import get_db
from backend.services import scanner

router = APIRouter()

class ScanRequest(BaseModel):
    path: str

@router.post("/scan")
def scan_folder(request: ScanRequest, db: Session = Depends(get_db)):
    if not os.path.exists(request.path):
        raise HTTPException(status_code=400, detail="Path does not exist")
    
    # Ideally this should be a background task
    try:
        result = scanner.scan_directory(request.path, db)
        return {"status": "completed", "details": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

import os
