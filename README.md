# AI Explainer: Automated Whiteboard Annotation System

> **PW Internship Screening Assignment**  
> An automated end-to-end system that takes a **static question slide image** and a **teacher's audio narration (Hindi/English/Hinglish)** to synthesize a broadcast-quality solution video with handwritten pen strokes, formulas, diagrams, highlights, and answer callouts synced in real time.

---

## 1. System Overview & Architecture

```
                    ┌─────────────────────────┐
                    │     Teacher's Voice     │
                    │ Hindi / English / Hinglish│
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │   Speech Recognition    │
                    │    Whisper / Akshar     │
                    │ (Word-Level Timestamps) │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │   Slide Layout & VLM    │
                    │   (Qwen2.5-VL / KanJian)│
                    │ Question, Options, Space│
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │     Central AI Brain    │
                    │ Subject Router & SymPy  │
                    │   (Math / Kinematics)   │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │ Visual Instruction Gen  │
                    │  Glyphic Pen Splines    │
                    │  (Parametric Strokes)   │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │ Timeline Sync & Remotion│
                    │  FFmpeg Video Pipeline  │
                    │ 2208x1250 @ 30fps H.264 │
                    └─────────────────────────┘
```

---

## 2. Core Capabilities & Architectural Components

### A. Stage 1: Multilingual Speech Ingestion (`app/speech/transcriber.py`)
- **Engine**: OpenAI Whisper (or byteknotlabsai/akshar for Indic dialects).
- **Phonetic & Word-Level Alignment**: Extracts fine-grained timestamps for every spoken token ($t_{start}, t_{end}$).
- **Hinglish Mathematical Normalization**:
  - Automatically understands mixed Hinglish phrasing:
    - *"distance between 2 points is given as under root of..."* $\rightarrow d = \sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2}$
    - *"4 minus 1 whole square plus 6 minus 2 whole square"* $\rightarrow (4 - 1)^2 + (6 - 2)^2$
    - *"d is equal to 5 units, option number C will be the answer"* $\rightarrow \text{Box } d=5\text{ units}, \text{ Circle Option (C)}$.

### B. Stage 2: Slide Layout & Whitespace Parsing (`app/vision/slide_analyzer.py`)
- Analyzes the input slide (e.g. 2208×1250 PhysicsWallah template or custom screenshot).
- Segments the canvas into:
  - **Question Text Bounding Box**
  - **Multiple-Choice Option Locations** ($A, B, C, D$)
  - **Free Whitespace Canvas**: Determines maximum unobstructed area for teacher annotations, avoiding collisions with headers, options, and watermarks.

### C. Stage 3: Central Reasoning Brain & Subject Specialists (`app/brain/`)
- **Subject Router (`subject_router.py`)**: Classifies the query domain (Mathematics, Physics Kinematics, Chemistry, Biology).
- **Symbolic Math Engine (`math_engine.py`)**: Uses **SymPy** to compute ground-truth solutions and generate algebraic intermediate steps:
  $$\Delta x = 4 - 1 = 3, \quad \Delta y = 6 - 2 = 4$$
  $$d = \sqrt{3^2 + 4^2} = \sqrt{9 + 16} = \sqrt{25} = 5$$
- **Instruction Planner (`instruction_planner.py`)**: Maps each reasoning step to the teacher's exact narration timestamp.

### D. Stage 4: Visual Instruction Generator (Glyphic Engine) (`app/visual/`)
- **Centerline Skeletal Strokes vs. Fonts**:
  - Standard fonts fill a closed contour polygon; real teachers write with a central pen trajectory that has width, curvature, and pressure.
  - The `GlyphicHandwritingEngine` represents every numeral, letter, operator ($=, +, -, \times, \div$), radical ($\sqrt{\phantom{x}}$), arrow, underline, and bounding box as parametric 2D paths.
- **B-Spline Smoothing**: Applies cubic spline interpolation (`scipy.interpolate.splprep`) to eliminate angular artifacts and yield authentic handwriting aesthetics.
- **Progressive Arc-Length Revelation**: At any time $t \in [t_{start}, t_{end}]$, the engine calculates the normalized progress $\alpha \in [0, 1]$ and renders the exact partial stroke up to length $s = \alpha \cdot L$, including an active glowing stylus tip.
- **Geometric Diagramming (`diagram_generator.py`)**: Automatically plots coordinate axes ($X, Y$), points $A(1, 2)$ and $B(4, 6)$, hypotenuse distance $d$, and right-triangle projection legs ($\Delta x, \Delta y$).

### E. Stage 5: Timeline Synchronization & Headless Video Compositor (`app/compositor/`)
- **Streaming Pipeline**: Rather than writing thousands of intermediate PNG frames to disk, frames are rendered in-memory and streamed directly to FFmpeg (`bin/ffmpeg`) via raw RGB pipes:
  - Video Codec: H.264 (High Profile, YUV420p, CRF 20, 30fps).
  - Audio Codec: AAC (Stereo, 192 kbps, 48 kHz).
  - Output Resolution: Native PhysicsWallah 2208×1250 (16:9 widescreen format).
- **Throughput**: Encodes 2,100 frames (~70s video) in **under 15 seconds** on Apple Silicon (~140 frames/sec, $4.7\times$ real-time).

---

## 3. Interview Notes: Key Engineering Decisions & Thinking

> *As noted in the PW screening guidelines, these notes capture the architectural tradeoffs and technical reasoning behind the implementation.*

1. **Why Stroke Skeletal Paths instead of TTF Fonts?**
   - Font rendering creates instant glyph appearances or clumsy opacity fades that look fake. Real teacher whiteboard videos rely on continuous, time-extended pen movement where strokes unfold from left to right or top to bottom. Centerline trajectory modeling is the only way to achieve authentic stylus dynamics.

2. **Handling Hinglish & Mathematical Speech Ambiguity:**
   - Teachers frequently say *"under root"* instead of *"square root"*, *"whole square"* instead of *"to the power of 2"*, and mix Hindi transition words (*"to yahan se..."*, *"isko calculate karenge..."*).
   - Our system decouples phonetic alignment from semantic math solving: Whisper captures the exact timestamps of spoken terms, while SymPy computes the mathematically rigorous expressions.

3. **Spatial Collision Avoidance:**
   - In educational video production, handwriting must never overlap the question statement or obscure watermark branding. The vision analyzer measures bounding boxes and defines a designated right-hand/bottom workspace with strict margin guards.

4. **In-Memory Pipe Streaming vs. Disk Storage:**
   - A 70-second video at 30 fps produces 2,100 frames. At 2208×1250, saving 2,100 uncompressed PNGs to disk would consume over 15 GB of temporary I/O, destroying performance. Streaming raw RGB bytes directly to FFmpeg `stdin` eliminates disk I/O completely and enables 14-second end-to-end rendering.

---

## 4. Quickstart Guide

### Prerequisites
- macOS or Linux with Python 3.10+
- FFmpeg installed (bundled automatically in `bin/ffmpeg` or via `imageio-ffmpeg`)

### Installation
```bash
# Clone and enter workspace
cd "Ai explainer"

# Ensure FFmpeg is executable
export PATH="$PWD/bin:$PATH"
```

### Running the Demo
To generate the solution video for the sample question and audio:
```bash
python3 demo_sample.py
```
*Output will be generated at:* `output/annotated_solution.mp4`

### Running on Custom Inputs (CLI)
```bash
python3 run_pipeline.py \
  --image question_slide.png \
  --audio sample_audio.mp3 \
  --output output/custom_solution.mp4 \
  --fps 30
```

### Running the Interactive Web Dashboards
```bash
python3 app/web/server.py
```
Then open in your browser:
- **Video Production Studio**: [http://localhost:8000/](http://localhost:8000/)
  - Watch the synthesized video with player controls.
  - Scrub timeline with word-synchronized speech recognition.
  - Step-by-step Glyphic stroke activation viewer.
  - Re-render video on-demand and download MP4.
- **Live Voice Whiteboard AI**: [http://localhost:8000/live](http://localhost:8000/live)
  - Speak into your microphone live (Hindi / English / Hinglish).
  - Real-time speech recognition and intent classification.
  - Live animated pen strokes drawing math formulas, coordinate diagrams, answer boxes, and option circles right as you speak!
  - Color palette, speed controls, clear board, and export image.

### Running Unit Tests
```bash
python3 -m unittest tests/test_pipeline.py -v
```

---

## 5. Project Directory Structure

```
Ai explainer/
├── README.md                          # Complete system documentation & interview notes
├── question_slide.png                 # Generated clean PW template question slide
├── sample_audio.mp3                   # Input teacher narration audio (70 seconds)
├── sample_video.mp4                   # Reference sample output video
├── sample_audio_transcript.json       # Cached transcript with word timestamps
├── demo_sample.py                     # Demo runner for the screening challenge
├── run_pipeline.py                    # Production CLI runner
├── bin/
│   └── ffmpeg                         # Symlinked high-performance FFmpeg 7.1
├── output/
│   └── annotated_solution.mp4         # Final synthesized solution video (2.4 MB)
├── app/
│   ├── config.py                      # System configuration, paths, color palettes
│   ├── pipeline.py                    # End-to-end pipeline orchestrator
│   ├── models/
│   │   └── schemas.py                 # Pydantic data schemas (Transcript, Plan, Strokes)
│   ├── speech/
│   │   └── transcriber.py             # Whisper STT & word-level timestamp alignment
│   ├── vision/
│   │   └── slide_analyzer.py          # Slide layout parser & whitespace detection
│   ├── brain/
│   │   ├── subject_router.py          # Subject domain classifier (Math, Physics, etc.)
│   │   ├── math_engine.py             # SymPy symbolic engine for exact derivations
│   │   └── instruction_planner.py     # Speech-to-visual instruction synthesizer
│   ├── visual/
│   │   ├── glyphic_handwriting.py     # Spline-based handwriting engine & pen physics
│   │   └── diagram_generator.py       # Geometric coordinate diagrams & triangle plots
│   ├── compositor/
│   │   ├── canvas_renderer.py         # 2D frame renderer with progressive stroke drawing
│   │   └── video_exporter.py          # FFmpeg streaming video multiplexer
│   └── web/
│       ├── server.py                  # FastAPI REST & WebSocket backend
│       └── static/
│           ├── index.html             # PhysicsWallah-themed web interface
│           ├── style.css              # Modern dark-mode styling
│           └── app.js                 # Interactive player & synchronized transcript
└── tests/
    └── test_pipeline.py               # Unit & integration test suite
```
