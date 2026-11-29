import os
import sys
import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

from app.pipeline import AnnotationPipeline

def main():
    image_path = "question_slide.png"
    audio_path = "sample_audio.mp3"
    output_path = "output/annotated_solution.mp4"
    cache_transcript = "sample_audio_transcript.json"

    print("=" * 60)
    print("PW Automated Annotation System - Processing Sample Task")
    print("=" * 60)
    print(f"Input Slide Image: {image_path}")
    print(f"Input Narration Audio: {audio_path}")
    print(f"Output Video Path: {output_path}")

    start_time = time.time()
    pipeline = AnnotationPipeline(whisper_model="base")

    def on_progress(pct, cur, total):
        sys.stdout.write(f"\rRendering Video: [{cur}/{total} frames] {pct:.1f}% complete")
        sys.stdout.flush()

    plan = pipeline.run(
        image_path=image_path,
        audio_path=audio_path,
        output_path=output_path,
        cache_transcript=cache_transcript,
        progress_callback=on_progress,
    )

    elapsed = time.time() - start_time
    print(f"\n\nVideo rendering completed successfully in {elapsed:.1f} seconds!")
    print(f"Output saved at: {output_path}")
    print(f"File size: {os.path.getsize(output_path) / (1024 * 1024):.2f} MB")

if __name__ == "__main__":
    main()
