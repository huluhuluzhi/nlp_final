"""Frontend orchestration for preset loading and direct SVG generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from config import settings
from services.direct_svg_client import DirectSVGClient, DirectSVGGenerationError
from services.preset_router import PresetRouter
from services.prompt_builder import DIRECT_SVG_SYSTEM_PROMPT, PromptBuilder, RevisionContext
from utils.file_utils import ensure_output_dirs, safe_name


@dataclass
class GenerationResult:
    mode: str
    svg_path: Path
    svg_content: str
    final_prompt: str
    display_name: str
    logs: list[str] = field(default_factory=list)
    preset_name: str = ""
    report: dict | None = None


class GenerationService:
    """Generate or revise SVGs without modifying renderer files."""

    def __init__(self) -> None:
        self.paths = ensure_output_dirs()
        self.router = PresetRouter()
        self.prompt_builder = PromptBuilder()
        self.direct_client = DirectSVGClient()

    def generate(self, user_prompt: str, *, output_name: str | None = None) -> GenerationResult:
        user_prompt = user_prompt.strip()
        if not user_prompt:
            raise ValueError("请输入生成需求。")

        preset = self.router.match(user_prompt)
        if preset:
            if not preset.exists:
                raise FileNotFoundError(
                    f"命中预设 {preset.name}，但未找到 {preset.svg_path}。请先运行 python main.py --all --format svg。"
                )
            return GenerationResult(
                mode="preset",
                svg_path=preset.svg_path,
                svg_content=preset.svg_path.read_text(encoding="utf-8"),
                final_prompt="命中预设案例：未调用模型，直接加载 outputs/svg 中的现成 SVG。",
                display_name=preset.display_name,
                logs=[f"已命中预设案例 {preset.name}：{preset.reason}，直接加载现有 SVG。"],
                preset_name=preset.name,
            )

        user_message = self.prompt_builder.build_generation_prompt(user_prompt)
        return self._run_direct_svg(user_message, output_name or self._session_name(user_prompt), mode="generated")

    def revise(self, revision_prompt: str, session) -> GenerationResult:
        revision_prompt = revision_prompt.strip()
        if not revision_prompt:
            raise ValueError("请输入修改要求。")
        if not getattr(session, "original_prompt", ""):
            raise ValueError("当前没有可修改的生成上下文，请先生成一个 SVG。")

        context = RevisionContext(
            original_prompt=session.original_prompt,
            current_svg_path=getattr(session, "svg_path", ""),
            current_mode=getattr(session, "mode", ""),
            current_svg_content=getattr(session, "svg_content", ""),
            history=list(getattr(session, "revision_history", [])),
        )
        user_message = self.prompt_builder.build_revision_prompt(revision_prompt, context)
        name_seed = f"{session.original_prompt}_{len(context.history) + 1}_revision"
        return self._run_direct_svg(user_message, self._session_name(name_seed), mode="revised")

    @staticmethod
    def _session_name(seed: str) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return safe_name(f"frontend_{timestamp}_{seed[:24]}")

    def _run_direct_svg(self, user_message: str, output_name: str, *, mode: str) -> GenerationResult:
        safe_output_name = safe_name(output_name)
        raw_path = self.paths["logs"] / f"{safe_output_name}_raw_response.txt"
        try:
            response = self.direct_client.generate_svg(user_message)
        except DirectSVGGenerationError as exc:
            raw_path.write_text(exc.raw or "", encoding="utf-8")
            raise RuntimeError(f"{exc} 原始响应已保存到：{raw_path}") from exc

        svg_path = self.paths["svg"] / f"{safe_output_name}.svg"
        self.direct_client.save_svg(response.svg, svg_path)
        raw_path.write_text(response.raw, encoding="utf-8")

        final_prompt = "\n\n".join(
            [
                "【System Prompt】",
                DIRECT_SVG_SYSTEM_PROMPT,
                "【User Prompt】",
                user_message,
            ]
        )
        logs = [
            f"模式：{mode}",
            "底层生成模式：direct-svg-api",
            f"模型：{settings.deepseek_model}",
            f"超时设置：{settings.deepseek_timeout}s",
            f"SVG：{svg_path}",
            f"原始响应：{raw_path}",
        ]
        if response.repaired:
            logs.append("模型首次输出不是完整 SVG，已自动纠偏重试并成功提取 SVG。")
        return GenerationResult(
            mode=mode,
            svg_path=svg_path,
            svg_content=response.svg,
            final_prompt=final_prompt,
            display_name=safe_output_name,
            logs=logs,
            report={
                "generation_mode": "direct-svg-api",
                "raw_response_chars": len(response.raw),
                "raw_response_path": str(raw_path),
                "auto_repaired": response.repaired,
            },
        )
