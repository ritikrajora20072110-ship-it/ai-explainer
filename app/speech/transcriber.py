import os
import json
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from app.models.schemas import AudioTranscript, SegmentTranscript, WordTimestamp
from app.config import FFMPEG_EXE

logger = logging.getLogger(__name__)

class AudioTranscriber:
    def __init__(self, model_name: str = "base"):
        self.model_name = model_name
        self._model = None
        # Ensure ffmpeg is in path
        if FFMPEG_EXE:
            ffmpeg_dir = str(Path(FFMPEG_EXE).parent)
            if ffmpeg_dir not in os.environ.get("PATH", ""):
                os.environ["PATH"] = f"{ffmpeg_dir}:{os.environ.get('PATH', '')}"

    def get_model(self):
        if self._model is None:
            try:
                import torch
                import whisper
                device = "mps" if torch.backends.mps.is_available() else "cpu"
                logger.info(f"Loading Whisper model '{self.model_name}' on {device}...")
                self._model = whisper.load_model(self.model_name, device="cpu")
            except ImportError as e:
                logger.error(f"Whisper/Torch not available: {e}")
                raise
        return self._model

    def transcribe(
        self,
        audio_path: str,
        language: Optional[str] = None,
        cache_path: Optional[str] = None,
    ) -> AudioTranscript:
        if cache_path and os.path.exists(cache_path):
            logger.info(f"Loading cached transcript from {cache_path}")
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if "full_text" in data and "duration" in data:
                    return AudioTranscript(**data)
                # Parse raw whisper output
                segments = []
                for s in data.get("segments", []):
                    words = [
                        WordTimestamp(
                            word=w.get("word", "").strip(),
                            start=round(float(w.get("start", 0.0)), 2),
                            end=round(float(w.get("end", 0.0)), 2),
                            probability=round(float(w.get("probability", 1.0)), 3),
                        )
                        for w in s.get("words", [])
                    ]
                    segments.append(
                        SegmentTranscript(
                            id=s.get("id", len(segments)),
                            start=round(float(s.get("start", 0.0)), 2),
                            end=round(float(s.get("end", 0.0)), 2),
                            text=s.get("text", "").strip(),
                            words=words,
                        )
                    )
                duration = segments[-1].end if segments else 0.0
                return AudioTranscript(
                    language=data.get("language", "en"),
                    duration=duration,
                    full_text=data.get("text", "").strip(),
                    segments=segments,
                )

        model = self.get_model()
        logger.info(f"Transcribing {audio_path}...")

        # Transcribe with word timestamps
        options = {
            "fp16": False,
            "word_timestamps": True,
            "verbose": False,
        }
        if language:
            options["language"] = language

        result = model.transcribe(audio_path, **options)

        segments: List[SegmentTranscript] = []
        for i, s in enumerate(result.get("segments", [])):
            words: List[WordTimestamp] = []
            for w in s.get("words", []):
                words.append(
                    WordTimestamp(
                        word=w.get("word", "").strip(),
                        start=round(float(w.get("start", 0.0)), 2),
                        end=round(float(w.get("end", 0.0)), 2),
                        probability=round(float(w.get("probability", 1.0)), 3),
                    )
                )

            segments.append(
                SegmentTranscript(
                    id=i,
                    start=round(float(s.get("start", 0.0)), 2),
                    end=round(float(s.get("end", 0.0)), 2),
                    text=s.get("text", "").strip(),
                    words=words,
                )
            )

        duration = segments[-1].end if segments else 0.0

        transcript = AudioTranscript(
            language=result.get("language", "en"),
            duration=duration,
            full_text=result.get("text", "").strip(),
            segments=segments,
        )

        if cache_path:
            os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(transcript.model_dump(), f, indent=2)

        return transcript

    @staticmethod
    def find_phrase_timing(transcript: AudioTranscript, keywords: List[str]) -> Optional[Dict[str, float]]:
        """Find the start and end timestamp of a phrase containing matching keywords."""
        keywords_lower = [k.lower() for k in keywords]
        for seg in transcript.segments:
            seg_text = seg.text.lower()
            if any(k in seg_text for k in keywords_lower):
                # Search words inside
                matched_words = [w for w in seg.words if any(k in w.word.lower() for k in keywords_lower)]
                if matched_words:
                    return {
                        "start": matched_words[0].start,
                        "end": matched_words[-1].end,
                        "text": seg.text
                    }
                return {"start": seg.start, "end": seg.end, "text": seg.text}
        return None
