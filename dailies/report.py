"""Self-contained HTML report generator."""

from __future__ import annotations

import base64
from datetime import datetime
from pathlib import Path

from .color import overall_mood
from .extract import ClipInfo, SceneFrame


def _img_to_data_uri(path: str) -> str:
    try:
        data = Path(path).read_bytes()
        b64 = base64.b64encode(data).decode()
        return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return ""


def _fmt_duration(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def _fmt_size(size_bytes: int) -> str:
    if size_bytes >= 1_073_741_824:
        return f"{size_bytes / 1_073_741_824:.1f} GB"
    if size_bytes >= 1_048_576:
        return f"{size_bytes / 1_048_576:.1f} MB"
    return f"{size_bytes / 1024:.0f} KB"


def _palette_html(colors: list[str]) -> str:
    if not colors:
        return '<span class="no-palette">no palette</span>'
    swatches = "".join(
        f'<span class="swatch" style="background:{c}" title="{c}"></span>'
        for c in colors
    )
    return f'<div class="palette">{swatches}</div>'


def _scene_card(scene: SceneFrame) -> str:
    data_uri = _img_to_data_uri(scene.thumbnail_path)
    tc = _fmt_duration(scene.timestamp)
    caption = scene.caption or "<em>no AI caption</em>"
    palette = _palette_html(scene.palette)
    mood = overall_mood(scene.palette)

    return f"""
    <div class="scene-card">
      <div class="scene-img-wrap">
        <img src="{data_uri}" alt="Scene {scene.scene_index}" loading="lazy"/>
        <span class="timecode">{tc}</span>
      </div>
      <div class="scene-body">
        <p class="caption">{caption}</p>
        <div class="scene-meta">
          {palette}
          <span class="mood-tag mood-{mood}">{mood}</span>
        </div>
      </div>
    </div>"""


def _clip_section(clip: ClipInfo, scenes: list[SceneFrame]) -> str:
    meta_items = []
    if clip.duration:
        meta_items.append(f"<strong>{_fmt_duration(clip.duration)}</strong>")
    if clip.width and clip.height:
        meta_items.append(f"{clip.width}×{clip.height}")
    if clip.fps:
        meta_items.append(f"{clip.fps} fps")
    if clip.codec:
        meta_items.append(clip.codec.upper())
    if clip.size_bytes:
        meta_items.append(_fmt_size(clip.size_bytes))

    meta_str = " &middot; ".join(meta_items)
    scene_cards = "\n".join(_scene_card(s) for s in scenes)

    return f"""
    <section class="clip-section">
      <div class="clip-header">
        <h2 class="clip-name">{clip.path.name}</h2>
        <div class="clip-meta">{meta_str}</div>
      </div>
      <div class="scene-grid">
        {scene_cards}
      </div>
    </section>"""


def generate_report(
    clips: list[ClipInfo],
    scenes_by_clip: dict[str, list[SceneFrame]],
    folder_name: str,
    output_path: Path,
    vision_model: str | None = None,
) -> None:
    total_duration = sum(c.duration for c in clips)
    total_size = sum(c.size_bytes for c in clips)
    total_scenes = sum(len(s) for s in scenes_by_clip.values())
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    clip_sections = ""
    for clip in clips:
        scenes = scenes_by_clip.get(str(clip.path), [])
        clip_sections += _clip_section(clip, scenes)

    vision_note = ""
    if vision_model:
        vision_note = f'<span class="vision-badge">AI: {vision_model}</span>'
    else:
        vision_note = '<span class="vision-badge off">AI: offline</span>'

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Dailies — {folder_name} — {now}</title>
<style>
:root {{
  --bg: #0d0d0d;
  --surface: #1a1a1a;
  --surface2: #252525;
  --border: #333;
  --text: #e8e8e8;
  --text2: #999;
  --accent: #e8a635;
  --accent2: #d4763b;
  --warm: #e8a635;
  --cool: #4a9eed;
  --neutral: #888;
  --font: "SF Mono", "Menlo", "Consolas", monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}}

* {{ margin: 0; padding: 0; box-sizing: border-box; }}

body {{
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}}

.container {{
  max-width: 1200px;
  margin: 0 auto;
  padding: 2rem 1.5rem;
}}

header {{
  border-bottom: 1px solid var(--border);
  padding-bottom: 1.5rem;
  margin-bottom: 2rem;
}}

.header-top {{
  display: flex;
  align-items: baseline;
  gap: 1rem;
  flex-wrap: wrap;
}}

h1 {{
  font-family: var(--font);
  font-size: 1.6rem;
  font-weight: 600;
  color: var(--accent);
  letter-spacing: -0.02em;
}}

h1 span {{
  color: var(--text2);
  font-weight: 400;
}}

.date {{
  font-family: var(--font);
  font-size: 0.85rem;
  color: var(--text2);
}}

.stats {{
  display: flex;
  gap: 1.5rem;
  margin-top: 0.75rem;
  flex-wrap: wrap;
}}

.stat {{
  font-family: var(--font);
  font-size: 0.8rem;
  color: var(--text2);
}}

.stat strong {{
  color: var(--text);
  font-weight: 600;
}}

.vision-badge {{
  font-family: var(--font);
  font-size: 0.7rem;
  padding: 0.2rem 0.5rem;
  border-radius: 3px;
  background: rgba(232, 166, 53, 0.15);
  color: var(--accent);
  border: 1px solid rgba(232, 166, 53, 0.3);
}}

.vision-badge.off {{
  background: rgba(255, 255, 255, 0.05);
  color: var(--text2);
  border-color: var(--border);
}}

.clip-section {{
  margin-bottom: 2.5rem;
}}

.clip-header {{
  display: flex;
  align-items: baseline;
  gap: 1rem;
  margin-bottom: 1rem;
  flex-wrap: wrap;
  border-left: 3px solid var(--accent);
  padding-left: 0.75rem;
}}

.clip-name {{
  font-family: var(--font);
  font-size: 1rem;
  font-weight: 600;
  color: var(--text);
}}

.clip-meta {{
  font-family: var(--font);
  font-size: 0.75rem;
  color: var(--text2);
}}

.scene-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1rem;
}}

.scene-card {{
  background: var(--surface);
  border-radius: 6px;
  overflow: hidden;
  border: 1px solid var(--border);
  transition: border-color 0.2s;
}}

.scene-card:hover {{
  border-color: var(--accent);
}}

.scene-img-wrap {{
  position: relative;
  overflow: hidden;
  background: #000;
}}

.scene-img-wrap img {{
  width: 100%;
  display: block;
  aspect-ratio: 16/9;
  object-fit: cover;
}}

.timecode {{
  position: absolute;
  bottom: 6px;
  right: 6px;
  font-family: var(--font);
  font-size: 0.7rem;
  background: rgba(0,0,0,0.8);
  color: var(--accent);
  padding: 2px 6px;
  border-radius: 3px;
}}

.scene-body {{
  padding: 0.75rem;
}}

.caption {{
  font-size: 0.82rem;
  color: var(--text);
  margin-bottom: 0.5rem;
  line-height: 1.45;
}}

.scene-meta {{
  display: flex;
  align-items: center;
  gap: 0.5rem;
}}

.palette {{
  display: flex;
  gap: 3px;
}}

.swatch {{
  width: 18px;
  height: 18px;
  border-radius: 3px;
  display: inline-block;
  border: 1px solid rgba(255,255,255,0.1);
}}

.no-palette {{
  font-size: 0.7rem;
  color: var(--text2);
}}

.mood-tag {{
  font-family: var(--font);
  font-size: 0.65rem;
  padding: 1px 6px;
  border-radius: 3px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}}

.mood-warm {{ background: rgba(232,166,53,0.15); color: var(--warm); }}
.mood-cool {{ background: rgba(74,158,237,0.15); color: var(--cool); }}
.mood-neutral {{ background: rgba(136,136,136,0.1); color: var(--neutral); }}
.mood-unknown {{ background: rgba(136,136,136,0.1); color: var(--neutral); }}

footer {{
  margin-top: 3rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
  font-family: var(--font);
  font-size: 0.7rem;
  color: var(--text2);
  text-align: center;
}}

@media (max-width: 600px) {{
  .scene-grid {{ grid-template-columns: 1fr; }}
  h1 {{ font-size: 1.2rem; }}
}}
</style>
</head>
<body>
<div class="container">
  <header>
    <div class="header-top">
      <h1>dailies <span>/ {folder_name}</span></h1>
      <span class="date">{now}</span>
      {vision_note}
    </div>
    <div class="stats">
      <span class="stat"><strong>{len(clips)}</strong> clips</span>
      <span class="stat"><strong>{total_scenes}</strong> scenes</span>
      <span class="stat"><strong>{_fmt_duration(total_duration)}</strong> total</span>
      <span class="stat"><strong>{_fmt_size(total_size)}</strong></span>
    </div>
  </header>

  {clip_sections}

  <footer>
    Generated by <strong>dailies</strong> v0.1.0 — local AI dailies for filmmakers
  </footer>
</div>
</body>
</html>"""

    output_path.write_text(html)
