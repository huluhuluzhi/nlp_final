"""High-level renderer that composes rich SVG scenes from reusable components."""

from __future__ import annotations

from renderers.base_renderer import BaseRenderer
from renderers.scenes import SceneComposer
from schemas import DiagramSpec


class InfographicComposer(BaseRenderer):
    template_name = "infographic.html.j2"

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.scene_composer = SceneComposer()

    def prepare_context(self, spec: DiagramSpec) -> dict:
        scene = self.scene_composer.compose(spec)
        return {
            "svg_markup": scene.svg,
            "scene_key": scene.scene_key,
            "composition_type": scene.composition_type,
            "canvas_width": scene.width,
            "canvas_height": scene.height,
        }

