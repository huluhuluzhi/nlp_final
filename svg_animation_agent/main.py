"""CLI orchestration: plan → layout → background → render → validate → screenshot."""

from __future__ import annotations

import argparse
import sys

from agents import ContentAgent, IntentAgent, RepairAgent, StoryboardAgent
from diffusion import BackgroundGenerator
from renderers import RENDERERS
from schemas import DiagramSpec
from utils.file_utils import ensure_output_dirs, safe_name
from utils.json_utils import save_json
from utils.screenshot_utils import capture_html_screenshot, capture_svg_screenshot
from utils.svg_exporter import export_standalone_svg
from validators import (
    AnimationValidator, LayoutValidator, ReportValidator, ScreenshotValidator,
    SVGValidator, StandaloneSVGValidator, VisualRichnessValidator,
)


EXAMPLE_NAMES = ("llm_principle", "word_embedding", "sysu_history", "coffee_chain", "video_ratio")
LAYOUT_CHOICES = (
    "auto", "horizontal_flow", "vertical_flow", "curved_flow", "radial", "grid", "swimlane",
    "timeline_alternating", "ratio_bars", "semantic_space", "pipeline_concept", "proportional_cards",
)
STYLE_CHOICES = ("editorial_warm_beige", "academic", "modern_card", "soft_gradient", "minimal_line", "glassmorphism", "blueprint")


class GenerationPipeline:
    """Small multi-agent pipeline with non-fatal background and screenshot stages."""

    def __init__(
        self,
        background_enabled: bool | None = None,
        screenshot_enabled: bool = True,
        screenshot_state: str = "full",
        layout_override: str = "auto",
        style_override: str | None = None,
        output_format: str = "both",
    ) -> None:
        self.paths = ensure_output_dirs()
        self.content_agent = ContentAgent()
        self.intent_agent = IntentAgent()
        self.storyboard_agent = StoryboardAgent()
        self.repair_agent = RepairAgent()
        self.background_generator = BackgroundGenerator(self.paths["backgrounds"], enabled=background_enabled)
        self.screenshot_enabled = screenshot_enabled
        self.screenshot_state = screenshot_state
        self.layout_override = layout_override
        self.style_override = style_override
        self.output_format = output_format
        self.svg_validator = SVGValidator()
        self.standalone_svg_validator = StandaloneSVGValidator()
        self.animation_validator = AnimationValidator()
        self.layout_validator = LayoutValidator()
        self.screenshot_validator = ScreenshotValidator()
        self.richness_validator = VisualRichnessValidator()
        self.report_validator = ReportValidator()

    def generate(self, name: str, prompt: str | None = None, example: str | None = None) -> dict:
        if example:
            spec = self.content_agent.from_example(example)
            source_prompt = spec.title
        elif prompt:
            spec = self.content_agent.generate(prompt, self.intent_agent.classify(prompt))
            source_prompt = prompt
        else:
            raise ValueError("either prompt or example is required")

        # `auto` deliberately lets the deterministic LayoutEngine choose after DeepSeek planning.
        if self.layout_override != "auto":
            spec.layout.strategy = self.layout_override
        if self.style_override:
            spec.visual.template_style = self.style_override
        else:
            spec.visual.template_style = "editorial_warm_beige"
        spec.theme.style = "editorial_warm_beige"
        spec.theme.primary_color = "#1A1A1A"
        spec.theme.accent_color = "#CD6F47"
        spec.theme.background = "#EFEAE0"
        spec = self.storyboard_agent.build(spec)
        output_name = safe_name(name)

        # One background per diagram; node icon diffusion is intentionally disabled.
        background = self.background_generator.generate(spec, output_name)
        spec.visual.background_mode = background.mode
        screenshot_path = self.paths["screenshots"] / f"{output_name}.png"
        screenshot_relative = f"outputs/screenshots/{screenshot_path.name}"

        logical_issues = self._logical_issues(spec)
        repair_actions: list[str] = []
        if logical_issues:
            spec, repair_actions = self.repair_agent.repair(spec, logical_issues, source_prompt)

        html = self._render(spec, background, screenshot_relative, "pending")
        svg_result = self.svg_validator.validate(html, spec)
        animation_result = self.animation_validator.validate(html, spec)
        layout_result = self.layout_validator.validate(html, spec)

        first_pass_errors = [*svg_result.get("errors", []), *animation_result.get("errors", [])]
        if first_pass_errors:
            repaired, actions = self.repair_agent.repair(spec, first_pass_errors, source_prompt)
            if actions:
                spec = repaired
                repair_actions.extend(actions)
                html = self._render(spec, background, screenshot_relative, "pending")
                svg_result = self.svg_validator.validate(html, spec)
                animation_result = self.animation_validator.validate(html, spec)
                layout_result = self.layout_validator.validate(html, spec)

        validation_status = "PASS" if svg_result["valid"] and animation_result["valid"] and layout_result["valid"] else "WARN"
        html = self._render(spec, background, screenshot_relative, validation_status)
        html_path = self.paths["html"] / f"{output_name}.html"
        standalone_path = self.paths["svg"] / f"{output_name}.svg"
        json_path = self.paths["json"] / f"{output_name}.json"
        eval_path = self.paths["logs"] / f"{output_name}_eval.json"
        layout_debug_path = self.paths["logs"] / f"{output_name}_layout_debug.json"
        if self.output_format == "both":
            html_path.write_text(html, encoding="utf-8")
        standalone_svg = export_standalone_svg(
            html, standalone_path, spec.title, f"{spec.subtitle}。{spec.summary}".strip("。"),
        )
        standalone_result = self.standalone_svg_validator.validate(standalone_path, standalone_svg)
        save_json(json_path, spec.model_dump(mode="json"))
        save_json(layout_debug_path, {
            "canvas": layout_result.get("canvas", [spec.layout.canvas_width, spec.layout.canvas_height]),
            "boxes": layout_result.get("boxes", []),
            "warnings": layout_result.get("layout_warnings", []),
            "overlap_count": layout_result.get("overlap_count", 0),
            "panel_overlap_count": layout_result.get("panel_overlap_count", 0),
            "card_overlap_count": layout_result.get("card_overlap_count", 0),
            "text_icon_overlap_count": layout_result.get("text_icon_overlap_count", 0),
            "text_card_overflow_count": layout_result.get("text_card_overflow_count", 0),
            "card_panel_overflow_count": layout_result.get("card_panel_overflow_count", 0),
            "path_text_cross_warning": layout_result.get("path_text_cross_warning", []),
            "alignment_warning": layout_result.get("alignment_warning", []),
            "layout_quality_pass": layout_result.get("layout_quality_pass", False),
            "out_of_bounds_count": layout_result.get("out_of_bounds_count", 0),
        })

        capture = (
            capture_html_screenshot(html_path, screenshot_path, self.screenshot_enabled, self.screenshot_state)
            if self.output_format == "both"
            else capture_svg_screenshot(standalone_path, screenshot_path, self.screenshot_enabled)
        )
        screenshot_result = self.screenshot_validator.validate(
            screenshot_path, attempted=self.screenshot_enabled, warning=capture.warning
        )
        richness_result = self.richness_validator.validate(html, layout_result)
        report = self.report_validator.build(
            output_name, spec, svg_result, animation_result, layout_result, screenshot_result,
            screenshot_relative, repair_actions, self.content_agent.last_mode, background.mode,
            richness_result, standalone_result,
        )
        report["screenshot_method"] = capture.method
        report["svg_path"] = f"outputs/svg/{standalone_path.name}"
        report["output_format"] = self.output_format
        report["layout_debug_path"] = f"outputs/logs/{layout_debug_path.name}"
        report["background_path"] = (
            f"outputs/backgrounds/{background.path.name}" if background.path else ""
        )
        report["screenshot_state"] = self.screenshot_state
        report["background_prompt"] = background.prompt
        report["normalization_actions"] = self.content_agent.last_normalizations
        if background.warning:
            report["warnings"].append(background.warning)
        if self.content_agent.last_error:
            report["warnings"].append(self.content_agent.last_error)
        save_json(eval_path, report)
        return report

    def _render(self, spec: DiagramSpec, background, screenshot_path: str, validation_status: str) -> str:
        return RENDERERS[spec.diagram_type]().render(
            spec, self.content_agent.last_mode, background.mode, background.relative_path,
            screenshot_path, validation_status,
        )

    @staticmethod
    def _logical_issues(spec: DiagramSpec) -> list[str]:
        issues: list[str] = []
        content_ids = spec.content_ids(include_edges=False)
        if len(content_ids) != len(set(content_ids)):
            issues.append("duplicate content ids")
        valid = set(spec.content_ids())
        issues.extend(f"animation target not found: {step.target_id}" for step in spec.animation_plan if step.target_id not in valid)
        return issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Natural language to animated SVG/HTML infographic")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--prompt", help="natural-language diagram request")
    source.add_argument("--example", choices=EXAMPLE_NAMES, help="generate a built-in example")
    source.add_argument("--all", action="store_true", help="generate all five built-in examples")
    parser.add_argument("--out", help="output basename for --prompt")

    screenshots = parser.add_mutually_exclusive_group()
    screenshots.add_argument("--screenshot", dest="screenshot", action="store_true", help="generate a PNG screenshot")
    screenshots.add_argument("--no-screenshot", dest="screenshot", action="store_false", help="skip PNG screenshot")
    diffusion = parser.add_mutually_exclusive_group()
    diffusion.add_argument("--diffusion-background", dest="diffusion_background", action="store_true", help="enable one Diffusion background per diagram")
    diffusion.add_argument("--no-diffusion", dest="diffusion_background", action="store_false", help="disable Diffusion and render a pure SVG background")
    parser.add_argument("--layout", choices=LAYOUT_CHOICES, default="auto", help="override layout strategy")
    parser.add_argument("--style", choices=STYLE_CHOICES, help="override visual template style")
    parser.add_argument(
        "--format", choices=("svg", "both"), default="both",
        help="write standalone SVG only, or SVG plus the interactive HTML preview",
    )
    parser.add_argument(
        "--screenshot-state", choices=("full", "initial"), default="full",
        help="capture the complete static infographic or the initial demo state",
    )
    parser.set_defaults(screenshot=True, diffusion_background=False)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    pipeline = GenerationPipeline(
        args.diffusion_background, args.screenshot, args.screenshot_state, args.layout, args.style,
        args.format,
    )
    try:
        if args.all:
            reports = [pipeline.generate(name=name, example=name) for name in EXAMPLE_NAMES]
            summary = pipeline.report_validator.summarize(reports)
            summary_path = pipeline.paths["logs"] / "evaluation_summary.json"
            save_json(summary_path, summary)
            print(f"Generated {len(reports)} examples. Summary: {summary_path}")
            print(f"SVG valid: {summary['svg_valid_rate']:.0%}; screenshots: {summary['screenshot_success_rate']:.0%}; layout pass: {summary['layout_pass_rate']:.0%}; overlaps: {summary['total_overlap_count']}")
            print(
                f"Layout quality: {summary['layout_quality_pass_rate']:.0%}; "
                f"path draw: {summary['total_path_draw_count']}; "
                f"dash flow: {summary['total_dash_flow_count']}; "
                f"forbidden animations: {summary['forbidden_animation_sample_count']}"
            )
            if any((summary["avg_text_icon_overlap_count"], summary["avg_text_card_overflow_count"],
                    summary["avg_card_panel_overflow_count"])):
                print("Warning: layout quality counters are non-zero; inspect *_layout_debug.json")
            return 0 if all(report["render_success"] for report in reports) else 1

        name = args.example if args.example else (args.out or "generated_diagram")
        report = pipeline.generate(name=name, example=args.example, prompt=args.prompt)
        primary = pipeline.paths["svg"] / (safe_name(name) + ".svg")
        print(f"Generated: {primary}")
        print(f"Generation mode: {report['generation_mode']}; background: {report['background_mode']}; screenshot: {report['screenshot_success']}")
        if report.get("warnings"):
            print(f"Warnings: {len(report['warnings'])} (see evaluation log)")
        if any(report.get(key, 0) for key in (
            "overlap_count", "out_of_bounds_count", "text_icon_overlap_count",
            "text_card_overflow_count", "card_panel_overflow_count",
        )):
            print(
                "Layout warning: "
                f"overlaps={report['overlap_count']}, text_icon={report['text_icon_overlap_count']}, "
                f"text_card={report['text_card_overflow_count']}, "
                f"card_panel={report['card_panel_overflow_count']}, "
                f"out_of_bounds={report['out_of_bounds_count']}"
            )
        print(f"Validation: {'PASS' if report['render_success'] else 'FAIL'}")
        return 0 if report["render_success"] else 1
    except Exception as exc:
        print(f"Generation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
