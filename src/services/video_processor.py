import os
import sys
import gc
from utils.file_utils import safe_remove

# Ensure src is in sys.path
_THIS_DIR = os.path.dirname(__file__)
_SRC_DIR  = os.path.abspath(os.path.join(_THIS_DIR, ".."))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from services.sign_to_text.sign_to_text_service import SignToTextService
from services.emotion_service import EmotionService
from services.tts_service.tts_service import TTSService
from services.audio_overlay_service import AudioOverlayService

# Initialize services globally so models are loaded lazily but only once
_sign_to_text_svc = SignToTextService()
_emotion_svc = EmotionService()
_tts_svc = TTSService()
_audio_overlay_svc = AudioOverlayService()

def process_video_note_sync(input_path: str) -> str:
    """
    Real video processing service for HandTalker.
    1. Extracts text from signs (SignToTextService)
    2. Extracts dominant emotion (EmotionService)
    3. Generates TTS audio (TTSService)
    4. Overlays audio onto video (AudioOverlayService)
    
    :param input_path: Path to the input video file (mp4, webm, etc.)
    :return: Path to the processed video file
    """
    print(f"Started processing video: {input_path}")
    
    # 1. Decode signs into text
    try:
        text = _sign_to_text_svc.transcribe(input_path)
        gc.collect() # Release handles
        if not text:
            # Fallback if nothing was recognized
            text = "Жесты не распознаны"
    except Exception as e:
        print(f"Error in SignToTextService: {e}")
        text = "Ошибка распознавания жестов"
        
    print(f"Recognized text: '{text}'")
        
    # 2. Extract emotion (for TTS modulation)
    try:
        emotion_data = _emotion_svc.analyze(input_path)
        gc.collect() # Release handles
        emotion = emotion_data.get("dominant_emotion", "neutral")
    except Exception as e:
        print(f"Error in EmotionService: {e}")
        emotion = "neutral"
        
    print(f"Detected emotion: '{emotion}'")

    audio_path = input_path.replace(".mp4", "_audio.wav")
    output_path = input_path.replace(".mp4", "_processed.mp4")

    # 3. Generate TTS audio based on text and emotion
    try:
        _tts_svc.synthesize(
            text=text,
            output_path=audio_path,
            emotion=emotion
        )
    except Exception as e:
        print(f"Error in TTSService: {e}")
        # fallback simple text audio if possible, or raise
        raise RuntimeError(f"Failed to generate TTS: {e}")

    # 4. Mix generated audio back to video
    try:
        _audio_overlay_svc.replace_audio(
            video_path=input_path,
            audio_path=audio_path,
            output_path=output_path
        )
    except Exception as e:
        print(f"Error in AudioOverlayService: {e}")
        raise RuntimeError(f"Failed to overlay audio: {e}")
    finally:
        # Cleanup temporary audio
        safe_remove(audio_path)
        gc.collect()

    print(f"Finished processing video: {output_path}")
    return output_path
