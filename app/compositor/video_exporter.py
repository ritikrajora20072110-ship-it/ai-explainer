import os
import subprocess
import logging
from typing import Optional, Callable
from PIL import Image

from app.config import FFMPEG_EXE, DEFAULT_FPS
from app.models.schemas import AnnotationPlan
from app.compositor.canvas_renderer import CanvasRenderer

logger = logging.getLogger(__name__)

class VideoExporter:
    """
    Renders the synchronized annotation timeline and multiplexes audio
    into a production-ready MP4 video via FFmpeg streaming.
    """

    def __init__(self, ffmpeg_path: Optional[str] = None):
        self.ffmpeg_path = ffmpeg_path or FFMPEG_EXE

    def export(
        self,
        renderer: CanvasRenderer,
        plan: AnnotationPlan,
        audio_path: str,
        output_path: str,
        fps: int = DEFAULT_FPS,
        progress_callback: Optional[Callable[[float, int, int], None]] = None,
    ) -> str:
        width, height = renderer.width, renderer.height
        duration = plan.duration
        total_frames = int(round(duration * fps))

        logger.info(f"Starting video export: {width}x{height} @ {fps}fps, {duration:.2f}s ({total_frames} frames)")
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        cmd = [
            self.ffmpeg_path,
            "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{width}x{height}",
            "-pix_fmt", "rgb24",
            "-r", str(fps),
            "-i", "pipe:0",               # Video stream from stdin
            "-i", audio_path,             # Audio stream from file
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-preset", "faster",
            "-crf", "20",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            output_path,
        ]

        logger.info(f"Running FFmpeg: {' '.join(cmd)}")
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )

        try:
            for frame_idx in range(total_frames):
                t = frame_idx / float(fps)
                frame = renderer.render_frame(t=t, plan=plan)

                # Convert to raw RGB bytes
                raw_bytes = frame.tobytes("raw", "RGB")
                proc.stdin.write(raw_bytes)

                if frame_idx % 30 == 0 or frame_idx == total_frames - 1:
                    pct = (frame_idx + 1) / total_frames * 100.0
                    if progress_callback:
                        progress_callback(pct, frame_idx + 1, total_frames)
                    if frame_idx % 150 == 0:
                        logger.info(f"Render progress: {pct:.1f}% ({frame_idx + 1}/{total_frames} frames)")

            try:
                proc.stdin.close()
            except Exception:
                pass

            stderr = proc.stderr.read()
            proc.wait()

            if proc.returncode != 0:
                err_msg = stderr.decode() if stderr else "Unknown error"
                logger.error(f"FFmpeg error (code {proc.returncode}): {err_msg}")
                raise RuntimeError(f"FFmpeg export failed: {err_msg}")

            logger.info(f"Successfully exported video to: {output_path}")
            return output_path

        except Exception as e:
            if proc.stdin:
                try:
                    proc.stdin.close()
                except Exception:
                    pass
            proc.kill()
            raise e
