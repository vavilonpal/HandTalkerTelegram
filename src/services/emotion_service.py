import cv2
import pandas as pd
from deepface import DeepFace


class EmotionService:

    SAMPLE_FPS = 1.0

    @staticmethod
    def analyze_video(video_path: str, sample_fps: float = 1.0) -> list[dict]:
        cap = cv2.VideoCapture(video_path)

        if not cap.isOpened():
            raise FileNotFoundError(f"Cannot open video: {video_path}")

        video_fps = cap.get(cv2.CAP_PROP_FPS)
        frame_interval = max(1, int(video_fps / sample_fps))

        results = []
        frame_idx = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % frame_interval == 0:
                timestamp = round(frame_idx / video_fps, 2)

                try:
                    analysis = DeepFace.analyze(
                        img_path=frame,
                        actions=["emotion"],
                        enforce_detection=False,
                        silent=True,
                    )

                    face = analysis[0] if isinstance(analysis, list) else analysis

                    emotions = {
                        k: round(float(v), 2)
                        for k, v in face["emotion"].items()
                    }

                    dominant = face["dominant_emotion"]

                except Exception:
                    emotions = {
                        "happy": 0,
                        "sad": 0,
                        "angry": 0,
                        "fear": 0,
                        "surprise": 0,
                        "neutral": 100,
                        "disgust": 0,
                    }
                    dominant = "neutral"

                results.append({
                    "timestamp": timestamp,
                    "dominant_emotion": dominant,
                    "emotions": emotions,
                })

            frame_idx += 1

        cap.release()
        return results