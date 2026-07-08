"""Validate standalone SVG output and the editorial visual contract."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path


FORBIDDEN_EMOJI = ("🚀", "✨", "🔥", "💡", "❤️", "👀", "⚡", "🎯", "🧠", "🤖")
FORBIDDEN_ANIMATIONS = (
    "anim-pop", "anim-bounce", "anim-jump", "anim-float-large",
    "anim-rotate", "anim-scale-big", "rotate-slow",
)
FORBIDDEN_COLORS = (
    "#2563eb", "#1d4ed8", "#60a5fa", "#7c3aed", "#059669", "#22c55e",
    "#dc2626", "#db2777", "#0f172a", "#ffffff", "#fff",
)


class StandaloneSVGValidator:
    def validate(self, path: Path, svg: str | None = None) -> dict:
        errors: list[str] = []
        warnings: list[str] = []
        generated = path.exists() and path.is_file()
        if not generated:
            return self._result(False, False, errors=["standalone SVG file was not generated"])
        text = svg if svg is not None else path.read_text(encoding="utf-8")
        try:
            root = ET.fromstring(text)
            valid_xml = root.tag.rsplit("}", 1)[-1] == "svg"
        except ET.ParseError as exc:
            valid_xml = False
            errors.append(f"standalone SVG XML parse failed: {exc}")
        if "<style" not in text:
            errors.append("standalone SVG does not contain an inline <style>")
        external_refs = re.findall(r'(?:href|xlink:href)=["\'](?!#|data:)([^"\']+)', text, re.I)
        if external_refs:
            errors.append(f"external dependencies found: {', '.join(external_refs[:3])}")
        forbidden_emoji = [item for item in FORBIDDEN_EMOJI if item in text]
        forbidden_colors = [item for item in FORBIDDEN_COLORS if re.search(re.escape(item), text, re.I)]
        forbidden_animation = [item for item in FORBIDDEN_ANIMATIONS if item in text]
        class_count = lambda name: len(re.findall(fr'class=["\'][^"\']*\b{name}\b[^"\']*["\']', text))
        path_draw_count = class_count("anim-path-draw")
        dash_flow_count = class_count("anim-dash-flow")
        line_grow_count = class_count("anim-line-grow")
        bar_grow_count = class_count("anim-bar-grow")
        steam_count = class_count("anim-steam-rise")
        fade_count = class_count("anim-fade-soft")
        focus_count = class_count("anim-stroke-focus")
        animation_count = sum((path_draw_count, dash_flow_count, line_grow_count,
                               bar_grow_count, steam_count, fade_count, focus_count))
        path_count = path_draw_count + dash_flow_count + line_grow_count
        animated_paths = re.findall(r'<(?:path|ellipse)\b[^>]*class=["\'][^"\']*(?:anim-path-draw|anim-dash-flow)[^"\']*["\'][^>]*>', text)
        missing_path_length = sum('pathLength="1"' not in tag for tag in animated_paths)
        if missing_path_length:
            errors.append(f"{missing_path_length} animated paths are missing pathLength=1")
        uses_palette = all(color.lower() in text.lower() for color in ("#EFEAE0", "#1A1A1A", "#CD6F47"))
        if not uses_palette:
            errors.append("warm beige editorial palette is incomplete")
        if forbidden_emoji:
            errors.append("forbidden emoji found")
        if forbidden_colors:
            warnings.append("legacy/forbidden colors remain")
        if forbidden_animation:
            errors.append("jumping, rotating or floating animation remains")
        keyframes_ok = "@keyframes drawPath" in text and "@keyframes dashFlow" in text
        if not keyframes_ok:
            errors.append("standalone animation keyframes are incomplete")
        if path_count < 1:
            warnings.append("no path animation class found")
        if path.stem == "coffee_chain" and steam_count == 0:
            errors.append("coffee_chain is missing the restrained steam animation")
        standalone_animation_ok = keyframes_ok and not forbidden_animation and animation_count > 0
        return self._result(
            generated, valid_xml and not errors, errors, warnings,
            uses_warm_beige_palette=uses_palette,
            forbidden_colors_found=forbidden_colors,
            forbidden_emoji_found=forbidden_emoji,
            path_animation_count=path_count,
            uses_jump_animation=bool(forbidden_animation),
            animation_count=animation_count,
            path_draw_count=path_draw_count,
            dash_flow_count=dash_flow_count,
            line_grow_count=line_grow_count,
            bar_grow_count=bar_grow_count,
            steam_animation_count=steam_count,
            fade_animation_count=fade_count,
            stroke_focus_count=focus_count,
            forbidden_animation_found=forbidden_animation,
            standalone_animation_ok=standalone_animation_ok,
            standalone_svg=not external_refs and "<style" in text,
            svg_path=path.as_posix(),
        )

    @staticmethod
    def _result(generated: bool, valid: bool, errors=None, warnings=None, **extra) -> dict:
        return {
            "svg_file_generated": generated,
            "svg_generated": generated,
            "svg_standalone_valid": valid,
            "standalone_svg": extra.pop("standalone_svg", False),
            "uses_warm_beige_palette": extra.pop("uses_warm_beige_palette", False),
            "forbidden_colors_found": extra.pop("forbidden_colors_found", []),
            "forbidden_emoji_found": extra.pop("forbidden_emoji_found", []),
            "path_animation_count": extra.pop("path_animation_count", 0),
            "uses_jump_animation": extra.pop("uses_jump_animation", False),
            "animation_count": extra.pop("animation_count", 0),
            "path_draw_count": extra.pop("path_draw_count", 0),
            "dash_flow_count": extra.pop("dash_flow_count", 0),
            "line_grow_count": extra.pop("line_grow_count", 0),
            "bar_grow_count": extra.pop("bar_grow_count", 0),
            "steam_animation_count": extra.pop("steam_animation_count", 0),
            "fade_animation_count": extra.pop("fade_animation_count", 0),
            "stroke_focus_count": extra.pop("stroke_focus_count", 0),
            "forbidden_animation_found": extra.pop("forbidden_animation_found", []),
            "standalone_animation_ok": extra.pop("standalone_animation_ok", False),
            "errors": errors or [], "warnings": warnings or [], **extra,
        }
