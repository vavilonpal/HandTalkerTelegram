
import os
from moviepy.editor import VideoFileClip, AudioFileClip, CompositeAudioClip
from moviepy.audio.AudioClip import AudioClip
from pydub import AudioSegment
import numpy as np
from utils.file_utils import safe_remove


def _volume_to_db(multiplier: float) -> float:
    """Convert a linear volume multiplier to dB gain for pydub."""
    if multiplier <= 0:
        return -120.0  # effectively mute
    return 20 * np.log10(multiplier)


class AudioOverlayService:
    """
    Overlays TTS-generated audio onto a video using moviepy and pydub.
    All audio processing is done at the Python level — no subprocess calls.
    """

    # ------------------------------------------------------------------
    def overlay(
        self,
        video_path:  str,
        audio_path:  str,
        output_path: str,
        tts_volume:  float = 1.0,
        orig_volume: float = 0.0,
    ) -> str:
        """
        Mix TTS audio onto the original video.

        Parameters
        ----------
        video_path  : Path to the original input video.
        audio_path  : Path to the TTS WAV file (from TTSService).
        output_path : Where to write the final MP4.
        tts_volume  : Volume multiplier for the TTS track (default 1.0).
        orig_volume : Volume multiplier for the original video audio
                      (0.0 = mute original, 1.0 = keep at original level).

        Returns
        -------
        str – absolute path to output_path after successful encoding.

        Notes
        -----
        The TTS audio is looped if shorter than the video, and trimmed if
        longer, so the output always has the exact same duration as the input.
        """
        for p, label in [(video_path, "video"), (audio_path, "audio")]:
            if not os.path.exists(p):
                raise FileNotFoundError(f"{label} file not found: {p}")

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        video = VideoFileClip(video_path)
        duration = video.duration

        # ── Prepare TTS audio clip ──────────────────────────────────────
        tts_clip, tts_tmp_path = self._prepare_audio_clip(
            audio_path=audio_path,
            duration=duration,
            volume=tts_volume,
        )

        # ── Prepare original audio clip ─────────────────────────────────
        audio_clips = [tts_clip]

        if orig_volume > 0.0 and video.audio is not None:
            orig_clip = video.audio.volumex(orig_volume)
            audio_clips.append(orig_clip)

        # ── Mix both tracks ─────────────────────────────────────────────
        mixed_audio = CompositeAudioClip(audio_clips)
        mixed_audio = mixed_audio.set_duration(duration)

        # ── Write output ────────────────────────────────────────────────
        result_video = video.set_audio(mixed_audio)
        result_video.write_videofile(
            output_path,
            codec="libx264",
            audio_codec="aac",
            audio_bitrate="192k",
            logger=None,        # suppress verbose moviepy output
        )

        # ── CLOSE EVERYTHING before trying to delete files ──────────────
        mixed_audio.close()
        for c in audio_clips:
            c.close()
        video.close()
        result_video.close()

        # ── Now safe to remove the temp WAV if we created one ───────────
        if tts_tmp_path:
            safe_remove(tts_tmp_path)

        return os.path.abspath(output_path)

    # ------------------------------------------------------------------
    def replace_audio(
        self,
        video_path:  str,
        audio_path:  str,
        output_path: str,
    ) -> str:
        """
        Completely replace the video's audio track with the TTS audio.
        Simpler than overlay() — no mixing, just sets a new audio track.

        Parameters
        ----------
        video_path  : Path to the original video.
        audio_path  : Path to the TTS WAV.
        output_path : Output MP4 path.

        Returns
        -------
        str – absolute path to output_path.
        """
        for p, label in [(video_path, "video"), (audio_path, "audio")]:
            if not os.path.exists(p):
                raise FileNotFoundError(f"{label} file not found: {p}")

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        video = VideoFileClip(video_path)
        duration = video.duration

        # ── Prepare TTS audio (loop / trim to video duration) ───────────
        tts_clip, tts_tmp_path = self._prepare_audio_clip(
            audio_path=audio_path,
            duration=duration,
            volume=1.0,
        )

        result_video = video.set_audio(tts_clip)
        result_video.write_videofile(
            output_path,
            codec="libx264",
            audio_codec="aac",
            audio_bitrate="192k",
            logger=None,
        )

        # ── Close all handles ──────────────────────────────────────────
        video.close()
        tts_clip.close()
        result_video.close()

        # ── Clean up temp WAV ──────────────────────────────────────────
        if tts_tmp_path:
            safe_remove(tts_tmp_path)

        return os.path.abspath(output_path)

    # ------------------------------------------------------------------
    def _prepare_audio_clip(
        self,
        audio_path: str,
        duration: float,
        volume: float = 1.0,
    ) -> tuple[AudioFileClip, str]:
        """
        Load an audio file, loop it if shorter than `duration`,
        trim it to exactly `duration` seconds, and apply volume scaling.

        Uses pydub for loop/trim so we stay in pure Python,
        then hands the result to moviepy as an AudioFileClip.

        Parameters
        ----------
        audio_path : Path to the source WAV/MP3 file.
        duration   : Target duration in seconds.
        volume     : Linear volume multiplier (1.0 = unchanged).

        Returns
        -------
        tuple[moviepy.AudioFileClip, str] – (clip, temp_path_for_cleanup)
        """
        import tempfile

        segment = AudioSegment.from_file(audio_path)
        target_ms = int(duration * 1000)
        audio_ms = len(segment)

        # ── Use silence instead of looping ──────────────────────────────
        # We create a silent segment of the target duration and overlay the speech
        # This ensures it plays only once.
        silence = AudioSegment.silent(duration=target_ms)
        segment = silence.overlay(segment)
        
        # Trim to exact duration just in case
        segment = segment[:target_ms]

        # ── Apply volume ────────────────────────────────────────────────
        if volume != 1.0:
            db_change = _volume_to_db(volume)
            segment = segment + db_change  # pydub uses += dB

        # ── Export to a temp WAV so moviepy can read it ─────────────────
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_path = tmp.name
        tmp.close()
        segment.export(tmp_path, format="wav")

        clip = AudioFileClip(tmp_path)

        return clip, tmp_path