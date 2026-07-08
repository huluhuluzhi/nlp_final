"""Optional background generation; icon generation remains for compatibility only."""

from .background_generator import BackgroundGenerator, BackgroundResult
from .icon_generator import IconGenerator

__all__ = ["BackgroundGenerator", "BackgroundResult", "IconGenerator"]
