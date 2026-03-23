from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
import os
import shutil

router = APIRouter(prefix="/videos", tags=["Videos"])

UPLOAD_DIR = "resources/videos"

# создаём папку если нет
os.makedirs(UPLOAD_DIR, exist_ok=True)
import uuid

# 📥 Загрузка видео
@router.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    if not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="File must be a video")

    filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {"filename": file.filename, "message": "Uploaded successfully"}


# 📤 Получение видео
@router.get("/{filename}")
def get_video(filename: str):
    file_path = os.path.join(UPLOAD_DIR, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video not found")

    return FileResponse(
        file_path,
        media_type="video/mp4",
        filename=filename
    )