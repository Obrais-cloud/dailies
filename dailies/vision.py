"""Ollama vision model integration for scene captioning."""

from __future__ import annotations

import base64
import json
from pathlib import Path

import requests

OLLAMA_HOST = "http://localhost:11434"

VISION_MODELS = [
    "llava:latest",
    "llava:13b",
    "llava:7b",
    "llama3.2-vision:latest",
    "llama3.2-vision:11b",
    "moondream:latest",
    "minicpm-v:latest",
]

CAPTION_PROMPT = (
    "You are a cinematographer reviewing dailies footage. "
    "Describe this frame in 1-2 sentences: what's in the shot, the framing, "
    "lighting quality, and any notable production details. "
    "Be specific and technical. Use film terminology."
)


def find_vision_model(host: str = OLLAMA_HOST) -> str | None:
    try:
        resp = requests.get(f"{host}/api/tags", timeout=5)
        resp.raise_for_status()
        local_models = [m["name"] for m in resp.json().get("models", [])]
    except Exception:
        return None

    for candidate in VISION_MODELS:
        if candidate in local_models:
            return candidate

    for model in local_models:
        name_lower = model.lower()
        if any(v in name_lower for v in ("llava", "vision", "moondream", "minicpm")):
            return model

    return None


def caption_frame(image_path: str, model: str, host: str = OLLAMA_HOST, prompt: str = CAPTION_PROMPT) -> str:
    img_bytes = Path(image_path).read_bytes()
    img_b64 = base64.b64encode(img_bytes).decode("utf-8")

    payload = {
        "model": model,
        "prompt": prompt,
        "images": [img_b64],
        "stream": False,
        "options": {"temperature": 0.3, "num_predict": 150},
    }

    try:
        resp = requests.post(f"{host}/api/generate", json=payload, timeout=120)
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception as e:
        return f"[caption unavailable: {e}]"


def check_ollama(host: str = OLLAMA_HOST) -> bool:
    try:
        resp = requests.get(f"{host}/api/tags", timeout=3)
        return resp.status_code == 200
    except Exception:
        return False
