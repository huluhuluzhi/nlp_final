"""Generate small auxiliary icons only; never generates the diagram itself."""

from __future__ import annotations

from pathlib import Path

from config import settings
from diffusion.fallback_icons import get_fallback_icon


class IconGenerator:
    POSITIVE_SUFFIX = "simple flat vector-style icon, centered object, white background, minimal, no text"
    NEGATIVE_PROMPT = "text, letters, watermark, logo, messy, blurry, low quality"

    def __init__(self, output_dir: Path, enabled: bool | None = None) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.enabled = settings.enable_diffusion if enabled is None else enabled
        self.mode = "disabled" if not self.enabled else "fallback"
        self._pipeline = None

    def generate(self, icon_prompt: str, item_id: str, label: str = "") -> tuple[str | None, str]:
        """Return (relative PNG path, fallback emoji), swallowing optional-stack errors."""
        fallback = get_fallback_icon(icon_prompt, label)
        if not self.enabled:
            return None, fallback
        try:
            pipe = self._get_pipeline()
            prompt = f"{icon_prompt}, {self.POSITIVE_SUFFIX}"
            image = pipe(
                prompt=prompt,
                negative_prompt=self.NEGATIVE_PROMPT,
                num_inference_steps=20,
                guidance_scale=7.0,
                width=256,
                height=256,
            ).images[0]
            output_path = self.output_dir / f"{item_id}.png"
            image.save(output_path)
            self.mode = "enabled"
            return f"../icons/{output_path.name}", fallback
        except Exception:
            # Missing package/model/GPU/network must never stop the main pipeline.
            self.mode = "fallback"
            return None, fallback

    def _get_pipeline(self):
        if self._pipeline is not None:
            return self._pipeline
        import torch
        from diffusers import StableDiffusionPipeline

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is not available")
        self._pipeline = StableDiffusionPipeline.from_pretrained(
            settings.diffusion_model,
            torch_dtype=torch.float16,
            safety_checker=None,
        ).to("cuda")
        return self._pipeline
