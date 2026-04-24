# dailies

Automated dailies report generator for filmmakers. Point it at a folder of footage — it extracts scenes, pulls color palettes, runs AI captions through a local Ollama vision model, and generates a self-contained HTML report.

100% local. No cloud, no API keys, no telemetry.

```
$ dailies report ./footage/day_07/

╭──────────────────────────────────────╮
│               dailies                │
╰──────────────── v0.1.0 ─────────────╯
  Found 12 clips in day_07
  Vision model: llava:latest

  Probing clips      ━━━━━━━━━━━━━━━━━━  12/12  0:00:02
  Extracting scenes  ━━━━━━━━━━━━━━━━━━  12/12  0:00:18
  Extracted 47 scene frames
  Extracting palettes ━━━━━━━━━━━━━━━━━  47/47  0:00:03
  AI captioning      ━━━━━━━━━━━━━━━━━━  47/47  0:04:12

  ✓ Report saved to ./footage/day_07/dailies_report.html
```

## What you get

A single, self-contained HTML file with:

- **Clip-by-clip breakdown** with technical metadata (resolution, codec, fps, duration, file size)
- **Scene thumbnails** extracted via ffmpeg scene detection
- **Color palettes** per scene with warm/cool/neutral mood tags
- **AI descriptions** from a local Ollama vision model (cinematographer-style notes)
- **Dark theme** designed for end-of-day review on set
- **Responsive** — works on a laptop, tablet, or phone

No external dependencies in the HTML. Email it, AirDrop it, open it anywhere.

## Install

```bash
cd dailies
pip install -e .
```

Requires:
- Python 3.11+
- ffmpeg / ffprobe in PATH
- [Ollama](https://ollama.com) running locally (optional — works without AI captions)

## Usage

### Basic report

```bash
dailies report ./footage/day_07/
```

### Skip AI captions (fast mode)

```bash
dailies report ./footage/day_07/ --no-ai
```

### Use a specific vision model

```bash
dailies report ./footage/ -m llama3.2-vision:11b
```

### Custom output path

```bash
dailies report ./footage/ -o ~/Desktop/day07_dailies.html
```

### Open in browser when done

```bash
dailies report ./footage/ --open
```

### Adjust scene detection sensitivity

```bash
# Lower = more scenes detected (default 0.3)
dailies report ./footage/ --threshold 0.2 --max-scenes 12
```

### Remote Ollama (fleet node)

```bash
dailies report ./footage/ --ollama-host http://mac-studio.local:11434
```

## Supported formats

MP4, MOV, MXF, AVI, MKV, MTS, M4V, WebM, R3D, BRAW, DNG — anything ffmpeg can read.

## Vision models

Auto-detects from your local Ollama models. Prefers (in order):
1. llava
2. llama3.2-vision
3. moondream
4. minicpm-v
5. Any model with "vision" in the name

## How it works

1. **Probe** — ffprobe extracts metadata (codec, resolution, fps, duration)
2. **Scene detect** — ffmpeg's scene filter finds shot boundaries; falls back to even sampling for static clips
3. **Thumbnails** — mid-scene frames extracted at 640px wide
4. **Color** — dominant colors extracted via quantization + deduplication from each thumbnail
5. **Caption** — each thumbnail sent to Ollama vision model with a cinematographer prompt
6. **Report** — everything assembled into a self-contained HTML page (images base64-embedded)

## License

MIT
