"""Color palette extraction from frames."""

from __future__ import annotations

import colorsys
from collections import Counter

import numpy as np
from PIL import Image


def extract_palette(image_path: str, n_colors: int = 5) -> list[str]:
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception:
        return []

    img = img.resize((150, 150))
    pixels = np.array(img).reshape(-1, 3)

    # Quantize to reduce color space then find dominant colors
    quantized = (pixels // 24) * 24 + 12
    tuples = [tuple(int(x) for x in p) for p in quantized]
    counts = Counter(tuples)

    # Filter out near-black and near-white
    filtered = {
        c: n for c, n in counts.items()
        if 30 < (c[0] + c[1] + c[2]) < 720
    }
    if not filtered:
        filtered = counts

    top = sorted(filtered.items(), key=lambda x: -x[1])[:n_colors * 3]

    # Deduplicate similar colors
    palette = []
    for color, _ in top:
        if len(palette) >= n_colors:
            break
        too_close = False
        for existing in palette:
            dist = sum((a - b) ** 2 for a, b in zip(color, existing)) ** 0.5
            if dist < 60:
                too_close = True
                break
        if not too_close:
            palette.append(color)

    return [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in palette]


def color_temperature_label(hex_color: str) -> str:
    r = int(hex_color[1:3], 16) / 255
    g = int(hex_color[3:5], 16) / 255
    b = int(hex_color[5:7], 16) / 255
    h, s, v = colorsys.rgb_to_hsv(r, g, b)

    if s < 0.15:
        return "neutral"
    if h < 0.08 or h > 0.92:
        return "warm"
    if 0.08 <= h < 0.18:
        return "warm"
    if 0.18 <= h < 0.45:
        return "neutral"
    if 0.45 <= h < 0.72:
        return "cool"
    return "neutral"


def overall_mood(palette: list[str]) -> str:
    if not palette:
        return "unknown"
    temps = [color_temperature_label(c) for c in palette]
    warm = temps.count("warm")
    cool = temps.count("cool")
    if warm > cool + 1:
        return "warm"
    if cool > warm + 1:
        return "cool"
    return "neutral"
