import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Auto-load .env file if present
_env_file = BASE_DIR / ".env"
if _env_file.exists():
    try:
        with open(_env_file, "r", encoding="utf-8") as _f:
            for _line in _f:
                _line = _line.strip()
                if _line and not _line.startswith("#") and "=" in _line:
                    _k, _v = _line.split("=", 1)
                    os.environ.setdefault(_k.strip(), _v.strip())
    except Exception:
        pass

# FFmpeg binary discovery
FFMPEG_EXE = os.environ.get("FFMPEG_PATH")
if not FFMPEG_EXE or not os.path.exists(FFMPEG_EXE):
    local_ffmpeg = BASE_DIR / "bin" / "ffmpeg"
    if local_ffmpeg.exists():
        FFMPEG_EXE = str(local_ffmpeg)
    else:
        try:
            import imageio_ffmpeg
            FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            FFMPEG_EXE = "ffmpeg"

DEFAULT_WIDTH = 2208
DEFAULT_HEIGHT = 1250
DEFAULT_FPS = 30

# Colors for annotations
PEN_COLORS = {
    "black": (30, 30, 35),
    "blue": (20, 50, 140),
    "red": (210, 35, 45),
    "green": (35, 145, 60),
    "yellow_highlight": (255, 230, 100, 100),
    "grey": (120, 120, 125),
}

# Typography
FONT_PATHS = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/Library/Fonts/Arial.ttf",
]

def get_system_font(size: int = 40):
    from PIL import ImageFont
    for fp in FONT_PATHS:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()
