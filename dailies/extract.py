"""Frame extraction and scene detection using ffmpeg."""

from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mxf", ".avi", ".mkv", ".mts", ".m4v", ".webm", ".r3d", ".braw", ".dng"}


@dataclass
class ClipInfo:
    path: Path
    duration: float = 0.0
    width: int = 0
    height: int = 0
    fps: str = ""
    codec: str = ""
    size_bytes: int = 0
    creation_time: str = ""


@dataclass
class SceneFrame:
    clip: ClipInfo
    timestamp: float = 0.0
    thumbnail_path: str = ""
    caption: str = ""
    palette: list[str] = field(default_factory=list)
    scene_index: int = 0


def find_videos(folder: Path) -> list[Path]:
    videos = []
    for f in sorted(folder.iterdir()):
        if f.is_file() and f.suffix.lower() in VIDEO_EXTENSIONS:
            videos.append(f)
    return videos


def probe_clip(video: Path) -> ClipInfo:
    cmd = [
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", str(video),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        data = json.loads(result.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return ClipInfo(path=video)

    info = ClipInfo(path=video)
    info.size_bytes = video.stat().st_size

    fmt = data.get("format", {})
    info.duration = float(fmt.get("duration", 0))
    info.creation_time = fmt.get("tags", {}).get("creation_time", "")

    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            info.width = int(stream.get("width", 0))
            info.height = int(stream.get("height", 0))
            info.codec = stream.get("codec_name", "")
            r_frame_rate = stream.get("r_frame_rate", "")
            if r_frame_rate and "/" in r_frame_rate:
                num, den = r_frame_rate.split("/")
                try:
                    fps_val = int(num) / int(den)
                    info.fps = f"{fps_val:.2f}"
                except (ValueError, ZeroDivisionError):
                    info.fps = r_frame_rate
            else:
                info.fps = r_frame_rate
            break

    return info


def detect_scenes(video: Path, threshold: float = 0.3, max_scenes: int = 20) -> list[float]:
    cmd = [
        "ffprobe", "-v", "quiet",
        "-f", "lavfi",
        f"movie={str(video)},select='gt(scene\\,{threshold})'",
        "-show_entries", "frame=pts_time",
        "-print_format", "json",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        data = json.loads(result.stdout)
        frames = data.get("frames", [])
        timestamps = [float(f["pts_time"]) for f in frames if "pts_time" in f]
        timestamps = [0.0] + timestamps[:max_scenes - 1]
        return timestamps
    except Exception:
        return [0.0]


def extract_frame(video: Path, timestamp: float, output: Path, width: int = 640) -> bool:
    cmd = [
        "ffmpeg", "-v", "quiet", "-y",
        "-ss", f"{timestamp:.3f}",
        "-i", str(video),
        "-vframes", "1",
        "-vf", f"scale={width}:-1",
        str(output),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=30)
        return result.returncode == 0 and output.exists()
    except subprocess.TimeoutExpired:
        return False


def extract_scenes(clip: ClipInfo, work_dir: Path, threshold: float = 0.3, max_scenes: int = 12) -> list[SceneFrame]:
    timestamps = detect_scenes(clip.path, threshold=threshold, max_scenes=max_scenes)

    if len(timestamps) < 2 and clip.duration > 5:
        count = min(max_scenes, max(3, int(clip.duration / 15)))
        step = clip.duration / (count + 1)
        timestamps = [step * (i + 1) for i in range(count)]

    scenes = []
    for i, ts in enumerate(timestamps):
        thumb_name = f"{clip.path.stem}_scene{i:03d}.jpg"
        thumb_path = work_dir / thumb_name
        if extract_frame(clip.path, ts, thumb_path):
            scenes.append(SceneFrame(
                clip=clip,
                timestamp=ts,
                thumbnail_path=str(thumb_path),
                scene_index=i,
            ))

    return scenes
