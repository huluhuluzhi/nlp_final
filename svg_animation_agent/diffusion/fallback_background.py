"""Pillow-only academic backgrounds used when Diffusion is disabled/unavailable."""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from schemas import DiagramSpec


PALETTES = {
    "flowchart": ((255, 250, 242), (238, 246, 255), (249, 115, 22)),
    "timeline": ((246, 250, 255), (236, 244, 255), (37, 99, 235)),
    "concept": ((246, 248, 255), (248, 243, 255), (99, 102, 241)),
    "ratio_chart": ((248, 250, 252), (240, 247, 255), (37, 99, 235)),
}


class FallbackBackground:
    def generate(self, spec: DiagramSpec, output_path: Path, width: int = 1200, height: int = 700) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        start, end, accent = PALETTES[spec.diagram_type]
        image = self.soft_gradient(width, height, start, end)
        if spec.diagram_type == "timeline":
            self.light_grid(image, accent)
        elif spec.diagram_type == "ratio_chart":
            self.abstract_dots(image, accent, seed=31)
        elif spec.diagram_type == "concept":
            self.abstract_dots(image, accent, seed=17)
            self.subtle_wave(image, accent)
        else:
            self.subtle_wave(image, accent)
            self.abstract_dots(image, accent, seed=7)
        image = image.filter(ImageFilter.GaussianBlur(radius=0.35))
        image.save(output_path, "PNG", optimize=True)
        return output_path

    @staticmethod
    def soft_gradient(width: int, height: int, start: tuple[int, int, int], end: tuple[int, int, int]) -> Image.Image:
        image = Image.new("RGB", (width, height), start)
        draw = ImageDraw.Draw(image)
        for y in range(height):
            ratio = y / max(1, height - 1)
            color = tuple(round(a + (b - a) * ratio) for a, b in zip(start, end))
            draw.line((0, y, width, y), fill=color)
        return image

    @staticmethod
    def abstract_dots(image: Image.Image, accent: tuple[int, int, int], seed: int = 1) -> None:
        rng = random.Random(seed)
        draw = ImageDraw.Draw(image, "RGBA")
        width, height = image.size
        for _ in range(44):
            radius = rng.randint(3, 18)
            x, y = rng.randint(20, width - 20), rng.randint(20, height - 20)
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(*accent, rng.randint(7, 20)))

    @staticmethod
    def light_grid(image: Image.Image, accent: tuple[int, int, int]) -> None:
        draw = ImageDraw.Draw(image, "RGBA")
        width, height = image.size
        for x in range(0, width, 48):
            draw.line((x, 0, x, height), fill=(*accent, 9), width=1)
        for y in range(0, height, 48):
            draw.line((0, y, width, y), fill=(*accent, 9), width=1)

    @staticmethod
    def subtle_wave(image: Image.Image, accent: tuple[int, int, int]) -> None:
        draw = ImageDraw.Draw(image, "RGBA")
        width, height = image.size
        for offset in (0, 32, 64):
            points = []
            for x in range(-20, width + 21, 12):
                y = height * 0.73 + offset + math.sin(x / 115) * 24
                points.append((x, y))
            draw.line(points, fill=(*accent, 13), width=2)
