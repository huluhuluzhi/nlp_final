"""Frontend service layer.

These modules deliberately sit outside the renderer implementation.  They
route preset requests, build strict prompts, and call the existing generation
pipeline without touching the manually tuned scene renderers.
"""

from .generation_service import GenerationResult, GenerationService
from .preset_router import PresetMatch, PresetRouter

__all__ = ["GenerationResult", "GenerationService", "PresetMatch", "PresetRouter"]
