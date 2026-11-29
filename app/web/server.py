import os
import sys
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.pipeline import AnnotationPipeline
from app.config import BASE_DIR, FFMPEG_EXE

app = FastAPI(title="PW Automated Whiteboard Annotation AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = AnnotationPipeline(whisper_model="base", ffmpeg_path=FFMPEG_EXE)

STATIC_DIR = BASE_DIR / "app" / "web" / "static"
OUTPUT_DIR = BASE_DIR / "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Mount static frontend
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/")
def get_index():
    return FileResponse(str(STATIC_DIR / "index.html"))

@app.get("/index.html")
def get_index_html():
    return FileResponse(str(STATIC_DIR / "index.html"))

@app.get("/live.html")
def get_live_html():
    return FileResponse(str(STATIC_DIR / "live.html"))

@app.get("/style.css")
def get_style_css():
    return FileResponse(str(STATIC_DIR / "style.css"), media_type="text/css")

@app.get("/live.css")
def get_live_css():
    return FileResponse(str(STATIC_DIR / "live.css"), media_type="text/css")

@app.get("/app.js")
def get_app_js():
    return FileResponse(str(STATIC_DIR / "app.js"), media_type="application/javascript")

@app.get("/live.js")
def get_live_js():
    return FileResponse(str(STATIC_DIR / "live.js"), media_type="application/javascript")

@app.get("/api/sample-info")
def get_sample_info():
    """Returns sample transcript and plan for instant UI inspection."""
    transcript_path = BASE_DIR / "sample_audio_transcript.json"
    slide_path = BASE_DIR / "question_slide.png"
    video_path = OUTPUT_DIR / "annotated_solution.mp4"

    transcript_data = {}
    if transcript_path.exists():
        import json
        with open(transcript_path, "r", encoding="utf-8") as f:
            transcript_data = json.load(f)

    return {
        "title": "Find the distance between the points A(1, 2) and B(4, 6)",
        "subject": "Mathematics (2D Coordinate Geometry)",
        "audio_file": "/api/audio",
        "video_file": "/api/video" if video_path.exists() else None,
        "transcript": transcript_data,
        "slide_image": "/api/slide",
        "video_exists": video_path.exists(),
        "video_size_mb": round(os.path.getsize(video_path) / (1024 * 1024), 2) if video_path.exists() else 0.0,
    }

@app.get("/api/slide")
def get_slide_image():
    slide_path = BASE_DIR / "question_slide.png"
    if slide_path.exists():
        return FileResponse(str(slide_path), media_type="image/png")
    return JSONResponse({"error": "Slide not found"}, status_code=404)

@app.get("/api/audio")
def get_audio():
    audio_path = BASE_DIR / "sample_audio.mp3"
    if audio_path.exists():
        return FileResponse(str(audio_path), media_type="audio/mpeg")
    return JSONResponse({"error": "Audio not found"}, status_code=404)

@app.get("/api/video")
def get_video():
    video_path = OUTPUT_DIR / "annotated_solution.mp4"
    if video_path.exists():
        return FileResponse(str(video_path), media_type="video/mp4")
    return JSONResponse({"error": "Video not found"}, status_code=404)

@app.post("/api/generate")
async def generate_video():
    """Generates the annotated solution video."""
    image_path = str(BASE_DIR / "question_slide.png")
    audio_path = str(BASE_DIR / "sample_audio.mp3")
    output_path = str(OUTPUT_DIR / "annotated_solution.mp4")
    cache_transcript = str(BASE_DIR / "sample_audio_transcript.json")

    plan = pipeline.run(
        image_path=image_path,
        audio_path=audio_path,
        output_path=output_path,
        cache_transcript=cache_transcript,
    )

    return {
        "status": "success",
        "video_url": "/api/video",
        "duration": plan.duration,
        "instructions_count": len(plan.instructions),
        "total_strokes": sum(len(i.strokes) for i in plan.instructions),
    }

from fastapi import FastAPI, Request
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import base64
from app.brain.live_intent_parser import LiveIntentParser
from app.db.mongo import MongoDBManager

class LiveSpeechRequest(BaseModel):
    text: str
    cursor_x: float = 120.0
    cursor_y: float = 120.0
    color: str = "black"
    scale: float = 1.0
    occupied_regions: Optional[List[Dict[str, Any]]] = None

class LiveAudioRequest(BaseModel):
    audio_base64: str
    cursor_x: float = 120.0
    cursor_y: float = 120.0
    color: str = "black"
    scale: float = 1.0
    occupied_regions: Optional[List[Dict[str, Any]]] = None

@app.get("/live")
def get_live_dashboard():
    """Serves the Live Voice Whiteboard Dashboard."""
    live_file = STATIC_DIR / "live.html"
    if live_file.exists():
        return FileResponse(str(live_file))
    return JSONResponse({"error": "Live dashboard not found"}, status_code=404)

@app.post("/api/live/parse-intent")
def parse_live_intent(req: LiveSpeechRequest):
    """Parses spoken text from microphone and generates dynamic stroke paths."""
    color_map = {
        "black": (30, 30, 35),
        "blue": (20, 50, 140),
        "red": (210, 35, 45),
        "green": (35, 145, 60),
    }
    rgb = color_map.get(req.color.lower(), (30, 30, 35))
    result = LiveIntentParser.parse_speech_to_strokes(
        text=req.text,
        current_canvas_cursor=(req.cursor_x, req.cursor_y),
        pen_color=rgb,
        scale=req.scale,
        occupied_regions=req.occupied_regions,
    )
    # Persist utterance to MongoDB
    doc_id = MongoDBManager.save_utterance(req.text, result)
    if doc_id:
        result["db_id"] = doc_id
    return result

@app.get("/api/live/history")
def get_live_history(limit: int = 50):
    """Returns recent speech and stroke history from MongoDB."""
    return {"history": MongoDBManager.get_recent_utterances(limit=limit)}

@app.post("/api/live/session")
def save_live_session(payload: Dict[str, Any]):
    """Persists a whiteboard session snapshot to MongoDB."""
    session_id = payload.get("session_id", "default_session")
    res = MongoDBManager.save_session(session_id, payload)
    return {"status": "saved" if res else "error", "session_id": session_id}

@app.get("/api/live/session/{session_id}")
def get_live_session(session_id: str):
    """Retrieves a whiteboard session snapshot from MongoDB."""
    data = MongoDBManager.get_session(session_id)
    if data:
        return data
    return JSONResponse({"error": "Session not found"}, status_code=404)

@app.post("/api/live/transcribe-audio")
async def transcribe_live_audio(req: LiveAudioRequest):
    """Transcribes mic-recorded audio base64 using Groq Whisper Large v3 Turbo and returns stroke paths."""
    temp_path = BASE_DIR / "output" / f"live_mic_{os.getpid()}.wav"
    try:
        audio_bytes = base64.b64decode(req.audio_base64)
        with open(temp_path, "wb") as f:
            f.write(audio_bytes)
        
        spoken_text = ""
        # 1. Try Groq Whisper Turbo first (ultra-fast cloud STT)
        groq_key = os.environ.get("GROQ_API_KEY", "")
        if groq_key:
            try:
                import httpx
                headers = {"Authorization": f"Bearer {groq_key}"}
                files = {"file": ("audio.wav", audio_bytes, "audio/wav")}
                data = {"model": "whisper-large-v3-turbo"}
                r = httpx.post("https://api.groq.com/openai/v1/audio/transcriptions", headers=headers, files=files, data=data, timeout=8.0)
                if r.status_code == 200:
                    spoken_text = r.json().get("text", "").strip()
            except Exception as e:
                print("Groq whisper notice:", e)

        # 2. Local fallback if cloud STT didn't respond
        if not spoken_text:
            transcript = pipeline.transcriber.transcribe(str(temp_path))
            spoken_text = transcript.full_text.strip()

        color_map = {
            "black": (30, 30, 35),
            "blue": (20, 50, 140),
            "red": (210, 35, 45),
            "green": (35, 145, 60),
        }
        rgb = color_map.get(req.color.lower(), (30, 30, 35))

        parsed = LiveIntentParser.parse_speech_to_strokes(
            text=spoken_text,
            current_canvas_cursor=(req.cursor_x, req.cursor_y),
            pen_color=rgb,
            scale=req.scale,
            occupied_regions=req.occupied_regions,
        )
        parsed["transcribed_text"] = spoken_text
        return parsed
    finally:
        if temp_path.exists():
            try:
                os.remove(temp_path)
            except Exception:
                pass

def start_server(port: int = 8000):
    uvicorn.run(app, host="0.0.0.0", port=port)

if __name__ == "__main__":
    start_server()
