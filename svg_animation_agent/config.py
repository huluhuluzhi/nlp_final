"""Central configuration; edit defaults here or override them with .env values."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:  # The offline fallback does not require python-dotenv.
    pass


@dataclass(frozen=True)
class Settings:
    project_root: Path = Path(__file__).resolve().parent
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
    deepseek_base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    deepseek_model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    deepseek_timeout: float = float(os.getenv("DEEPSEEK_TIMEOUT", "180"))
    deepseek_svg_max_tokens: int = int(os.getenv("DEEPSEEK_SVG_MAX_TOKENS", "12000"))
    enable_diffusion: bool = os.getenv("ENABLE_DIFFUSION", "false").lower() in {"1", "true", "yes"}
    enable_diffusion_background: bool = os.getenv("ENABLE_DIFFUSION_BACKGROUND", "false").lower() in {"1", "true", "yes"}
    diffusion_model: str = os.getenv("DIFFUSION_MODEL", "stable-diffusion-v1-5/stable-diffusion-v1-5")
    background_opacity: float = float(os.getenv("BACKGROUND_OPACITY", "0.12"))
    autoplay_interval_ms: int = int(os.getenv("AUTOPLAY_INTERVAL_MS", "1500"))


settings = Settings()
