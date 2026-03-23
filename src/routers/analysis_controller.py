import os
from fastapi import APIRouter, UploadFile, File, HTTPException

from src.services.emotion_service import EmotionService


router = APIRouter(prefix="/analysis", tags=["Analysis"])

UPLOAD_DIR = "resources/videos"

@router.post("/video/{filename}")
async def analyze_video(filename: str):

    file_path = os.path.join(UPLOAD_DIR, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video not found")

    results = EmotionService.analyze_video(file_path);


    return {
        "text": "Привет как дела",
        "emotion": "happy"
    }