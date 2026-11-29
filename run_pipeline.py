#!/usr/bin/env python3
import argparse
import os
import sys
import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

from app.pipeline import AnnotationPipeline
from app.config import DEFAULT_FPS

def parse_args():
    parser = argparse.ArgumentParser(
        description="Automated Teacher Whiteboard Annotation & Video Generation System"
    )
    parser.add_argument(
        "--image",
        type=str,
        default="question_slide.png",
        help="Path to static question background image",
    )
    parser.add_argument(
        "--audio",
        type=str,
        default="sample_audio.mp3",
        help="Path to teacher audio narration (Hindi/English/Hinglish)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output/annotated_solution.mp4",
        help="Path to save generated MP4 video",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="base",
        help="Whisper model name (tiny, base, small, medium)",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=DEFAULT_FPS,
        help="Video frame rate (default: 30)",
    )
    parser.add_argument(
        "--cache",
        type=str,
        default="sample_audio_transcript.json",
        help="Path to cached transcript JSON",
    )
    return parser.parse_args()

def main():
    args = parse_args()

    if not os.path.exists(args.image):
        print(f"Error: Input image '{args.image}' not found.")
        sys.exit(1)
    if not os.path.exists(args.audio):
        print(f"Error: Input audio '{args.audio}' not found.")
        sys.exit(1)

    print("=" * 65)
    print("AI Explainer — Automated Teacher Whiteboard Annotation System")
    print("=" * 65)
    print(f"Slide Image : {args.image}")
    print(f"Audio File  : {args.audio}")
    print(f"Output Video: {args.output}")
    print(f"Whisper STT : {args.model}")
    print(f"FPS Rate    : {args.fps}")
    print("=" * 65)

    start_time = time.time()
    pipeline = AnnotationPipeline(whisper_model=args.model)

    def progress_bar(pct, cur, total):
        bar_len = 30
        filled = int(round(bar_len * pct / 100.0))
        bar = "█" * filled + "░" * (bar_len - filled)
        sys.stdout.write(f"\rProgress: [{bar}] {pct:5.1f}% ({cur}/{total} frames)")
        sys.stdout.flush()

    plan = pipeline.run(
        image_path=args.image,
        audio_path=args.audio,
        output_path=args.output,
        cache_transcript=args.cache if os.path.exists(args.cache) else None,
        progress_callback=progress_bar,
    )

    elapsed = time.time() - start_time
    file_size_mb = os.path.getsize(args.output) / (1024 * 1024)
    print(f"\n\nVideo rendered successfully in {elapsed:.1f}s!")
    print(f"Output File: {args.output} ({file_size_mb:.2f} MB)")
    print(f"Subject: {plan.subject.value} | Topic: {plan.topic}")
    print(f"Instructions: {len(plan.instructions)} | Total Strokes: {sum(len(i.strokes) for i in plan.instructions)}")

if __name__ == "__main__":
    main()
