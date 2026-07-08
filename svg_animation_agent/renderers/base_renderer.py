"""Shared Jinja environment and metadata wiring for every SVG renderer."""

from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from agents.animation_agent import AnimationAgent
from config import settings
from schemas import DiagramSpec
from utils.layout_utils import LayoutEngine
from renderers.svg_document import apply_editorial_palette


class BaseRenderer:
    template_name = "base.html.j2"

    def __init__(self, template_dir: Path | None = None) -> None:
        template_dir = template_dir or Path(__file__).resolve().parents[1] / "templates"
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(("html", "xml", "j2")),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.layout_engine = LayoutEngine()

    def render(
        self,
        spec: DiagramSpec,
        generation_mode: str,
        background_mode: str,
        background_path: str = "",
        screenshot_path: str = "",
        validation_status: str = "pending",
    ) -> str:
        template = self.env.get_template(self.template_name)
        context = self.prepare_context(spec)
        width = int(context.pop("canvas_width", spec.layout.canvas_width))
        height = int(context.pop("canvas_height", spec.layout.canvas_height))
        spec.layout.canvas_width, spec.layout.canvas_height = width, height
        animation_config = AnimationAgent().build_config(spec)
        configured_opacity = max(0.04, min(0.20, settings.background_opacity))
        # The Pillow fallback is already a pre-muted pastel image. Applying the
        # Diffusion opacity (normally ~0.12) to it a second time makes it almost
        # indistinguishable from white. Diffusion images stay lightly overlaid;
        # the intrinsically low-contrast fallback can safely be more opaque.
        background_opacity = (
            max(0.62, min(0.88, configured_opacity * 5.5))
            if background_mode == "fallback"
            else configured_opacity
        )
        rendered = template.render(
            spec=spec,
            width=width,
            height=height,
            generation_mode=generation_mode,
            background_mode=background_mode,
            background_path=background_path,
            background_opacity=background_opacity,
            screenshot_path=screenshot_path,
            validation_status=validation_status,
            content_count=spec.content_count(),
            autoplay_interval=settings.autoplay_interval_ms,
            animation_json=json.dumps(animation_config, ensure_ascii=False).replace("</", "<\\/"),
            **context,
        )
        return apply_editorial_palette(rendered)

    def prepare_context(self, spec: DiagramSpec) -> dict:
        return {}
