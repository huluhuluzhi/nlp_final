"""Semantic emoji fallbacks displayed when local diffusion is unavailable."""

from __future__ import annotations


ICON_KEYWORDS = {
    "plant": "🌱", "种植": "🌱", "picking": "🧺", "采摘": "🧺",
    "roast": "🔥", "烘焙": "🔥", "grind": "⚙️", "研磨": "⚙️",
    "brew": "☕", "冲煮": "☕", "coffee": "☕",
    "token": "🔤", "文本": "📝", "document": "📝",
    "transformer": "🧠", "attention": "🧠", "embedding": "📍", "vector": "📐",
    "university": "🏛️", "大学": "🏛️", "video": "▶️", "platform": "▶️",
    "prediction": "📊", "概率": "📊", "output": "✨", "任务": "🧩",
}


def get_fallback_icon(*texts: str) -> str:
    haystack = " ".join(texts).lower()
    for keyword, icon in ICON_KEYWORDS.items():
        if keyword in haystack:
            return icon
    return "◆"
