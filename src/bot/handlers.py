import os
import asyncio
from aiogram import Router, F
from aiogram.types import Message, FSInputFile
from aiogram.filters import Command

# import the dummy service
from services.video_processor import process_video_note_sync
from utils.file_utils import safe_remove

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я бот для обработки кружков (Video Notes).\n"
        "Отправь мне кружок (Video Note), и я его озвучу/переработаю."
    )

@router.message(F.video_note)
async def handle_video_note(message: Message, bot):
    await message.answer("Получил кружок! Обрабатываю...")
    
    # Download the video note
    video_note = message.video_note
    file_id = video_note.file_id
    file_info = await bot.get_file(file_id)
    file_path = file_info.file_path
    
    # Create temp directory if not exists
    os.makedirs("temp", exist_ok=True)
    
    downloaded_file_path = f"temp/{file_id}.mp4"
    processed_file_path = None
    
    await bot.download_file(file_path, downloaded_file_path)
    
    try:
        # Process the video note (using the stub service in a separate thread so it doesn't block async loop)
        processed_file_path = await asyncio.to_thread(process_video_note_sync, downloaded_file_path)
        
        # Send it back
        video_file = FSInputFile(processed_file_path)
        await message.answer_video_note(video_file)
        
    except Exception as e:
        await message.answer(f"Произошла ошибка при обработке: {str(e)}")
    finally:
        # Cleanup: delete the downloaded and processed files
        safe_remove(downloaded_file_path)
        if processed_file_path:
            safe_remove(processed_file_path)
