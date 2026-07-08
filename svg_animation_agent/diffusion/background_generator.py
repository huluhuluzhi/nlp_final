"""Optional single-image Diffusion background with a deterministic fallback."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageEnhance

from config import settings
from diffusion.fallback_background import FallbackBackground
from schemas import DiagramSpec


@dataclass
class BackgroundResult:
    path: Path | None
    relative_path: str
    mode: str
    warning: str = ""
    prompt: str = ""


class BackgroundGenerator:
    NEGATIVE_PROMPT = (
        "text, letters, words, logo, watermark, signature, messy, cluttered, blurry, "
        "high contrast, realistic face, people, noisy"
    )

    def __init__(self, output_dir: Path, enabled: bool | None = None) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.enabled = settings.enable_diffusion_background if enabled is None else enabled
        self._pipeline = None
        self.fallback = FallbackBackground()

    def generate(self, spec: DiagramSpec, name: str) -> BackgroundResult:
        output_path = self.output_dir / f"{name}_bg.png"
        prompt = self.build_prompt(spec)
        if self.enabled:
            try:
                image = self._generate_diffusion(prompt)
                image.save(output_path, "PNG", optimize=True)
                return BackgroundResult(output_path, f"../backgrounds/{output_path.name}", "diffusion", prompt=prompt)
            except Exception as exc:
                warning = f"Diffusion background failed; Pillow fallback used: {exc}"
                self.fallback.generate(spec, output_path, spec.layout.canvas_width, spec.layout.canvas_height)
                return BackgroundResult(output_path, f"../backgrounds/{output_path.name}", "fallback", warning, prompt)

        # Static SVG quality is the default project focus.  When Diffusion is
        # disabled we do not create a fallback bitmap either; the composer
        # provides its own subtle gradients/patterns as pure SVG primitives.
        return BackgroundResult(None, "", "none", prompt=prompt)

    @staticmethod
    def build_prompt(spec: DiagramSpec) -> str:
        if spec.diagram_type == "flowchart" and ("咖啡" in spec.title or "coffee" in spec.title.lower()):
            subject = "soft abstract coffee bean pattern, warm beige background"
        elif spec.diagram_type == "timeline":
            subject = "soft abstract campus timeline background, light blue, no logo"
        elif spec.diagram_type == "ratio_chart":
            subject = "soft abstract media platform background, simple bars and circles"
        elif "词向量" in spec.title or "embedding" in spec.title.lower():
            subject = "soft abstract semantic space dots and lines, blue and purple"
        else:
            subject = "soft abstract neural network pattern, blue gradient"
        return f"{subject}, minimal, low contrast, no text, clean academic infographic background"

    def _generate_diffusion(self, prompt: str) -> Image.Image:
        import torch

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is unavailable; CPU background generation is intentionally disabled")
        pipe = self._get_pipeline(torch)
        # SD 1.5 is generated smaller for 8 GB GPUs, then resized to the report canvas.
        image = pipe(
            prompt=prompt,
            negative_prompt=self.NEGATIVE_PROMPT,
            num_inference_steps=18,
            guidance_scale=6.5,
            width=768,
            height=448,
        ).images[0].convert("RGB")
        image = image.resize((1200, 700), Image.Resampling.LANCZOS)
        image = ImageEnhance.Contrast(image).enhance(0.72)
        return Image.blend(image, Image.new("RGB", image.size, "white"), 0.42)

    def _get_pipeline(self, torch):
        if self._pipeline is not None:
            return self._pipeline
        from diffusers import StableDiffusionPipeline

        self._pipeline = StableDiffusionPipeline.from_pretrained(
            settings.diffusion_model,
            torch_dtype=torch.float16,
            safety_checker=None,
        ).to("cuda")
        self._pipeline.enable_attention_slicing()
        return self._pipeline
