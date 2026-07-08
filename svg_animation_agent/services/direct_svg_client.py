"""Direct DeepSeek-to-SVG client used by the Streamlit frontend."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from config import settings
from services.prompt_builder import DIRECT_SVG_SYSTEM_PROMPT


@dataclass
class DirectSVGResponse:
    svg: str
    raw: str
    model: str
    repaired: bool = False


class DirectSVGGenerationError(RuntimeError):
    """Raised when the model response cannot be converted into a complete SVG."""

    def __init__(self, message: str, raw: str = "") -> None:
        super().__init__(message)
        self.raw = raw


class DirectSVGClient:
    """Call DeepSeek and require a final standalone SVG response."""

    def __init__(self) -> None:
        self.available = False
        self.client = None
        if not settings.deepseek_api_key:
            return
        try:
            from openai import OpenAI

            self.client = OpenAI(
                api_key=settings.deepseek_api_key,
                base_url=settings.deepseek_base_url,
                timeout=settings.deepseek_timeout,
                max_retries=2,
            )
            self.available = True
        except ImportError:
            self.available = False

    def generate_svg(self, user_prompt: str) -> DirectSVGResponse:
        if not self.available or self.client is None:
            raise RuntimeError("DeepSeek API 不可用：请检查 openai 依赖和 DEEPSEEK_API_KEY。")

        raw = self._chat(user_prompt, temperature=0.18)
        svg = self.extract_svg(raw)
        if svg:
            return DirectSVGResponse(svg=svg, raw=raw, model=settings.deepseek_model, repaired=False)

        # Some long-output / thinking models answer with explanation first or
        # forget the closing </svg>. Ask for a compact correction once, using
        # the previous output as evidence. This keeps the frontend direct-SVG
        # design while avoiding a silent fallback.
        repair_prompt = self._build_repair_prompt(user_prompt, raw)
        repaired_raw = self._chat(repair_prompt, temperature=0.05)
        repaired_svg = self.extract_svg(repaired_raw)
        if repaired_svg:
            return DirectSVGResponse(
                svg=repaired_svg,
                raw=f"{raw}\n\n<!-- RETRY RESPONSE -->\n\n{repaired_raw}",
                model=settings.deepseek_model,
                repaired=True,
            )

        reason = self.diagnose_raw(raw + "\n\n" + repaired_raw)
        raise DirectSVGGenerationError(
            f"DeepSeek 返回内容中仍没有检测到完整 <svg>...</svg>。{reason}",
            raw=f"{raw}\n\n<!-- RETRY RESPONSE -->\n\n{repaired_raw}",
        )

    def _chat(self, user_prompt: str, *, temperature: float) -> str:
        try:
            response = self.client.chat.completions.create(
                model=settings.deepseek_model,
                temperature=temperature,
                max_tokens=settings.deepseek_svg_max_tokens,
                messages=[
                    {"role": "system", "content": DIRECT_SVG_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception as exc:
            raise RuntimeError(
                "DeepSeek 直接生成 SVG 失败："
                f"{exc}。如果使用 thinking/长输出模型，建议在 .env 中把 "
                "DEEPSEEK_TIMEOUT 调到 300，并确认网络与 base_url 正常。"
            ) from exc

        message = response.choices[0].message
        content = message.content or ""
        if not content:
            # Some OpenAI-compatible thinking endpoints expose a reasoning
            # field but no final answer. Surface that clue in the raw log.
            reasoning = getattr(message, "reasoning_content", "") or ""
            content = reasoning
        return content

    @staticmethod
    def _build_repair_prompt(original_prompt: str, raw: str) -> str:
        excerpt = raw.strip()
        if len(excerpt) > 10000:
            excerpt = excerpt[:5000] + "\n\n<!-- 中间内容省略 -->\n\n" + excerpt[-5000:]
        return f"""你上一次没有输出可直接保存的完整 SVG。

请立即修正：只输出一个完整 standalone SVG 文档，必须从 <svg 开始或 XML 声明开始，必须以 </svg> 结束。
不要输出解释，不要输出 markdown，不要输出 HTML，不要输出 JSON。
请控制复杂度，优先生成 1500x950 的简洁教学信息图，避免超长导致截断。

原始用户需求：
{original_prompt}

你上一次的输出摘录：
{excerpt}
"""

    @staticmethod
    def extract_svg(text: str) -> str:
        """Extract a complete SVG document from a raw model response."""

        text = (text or "").strip()
        if not text:
            return ""

        # Remove common Markdown fences around the entire response.
        text = re.sub(r"^\s*```(?:svg|xml|html)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```\s*$", "", text)

        # Prefer XML declaration + SVG, but also support prose before SVG.
        match = re.search(r"(<\?xml[^>]*>\s*)?<svg\b[\s\S]*?</svg>", text, flags=re.IGNORECASE)
        if not match:
            return ""

        svg = match.group(0).strip()
        # Strip accidental trailing Markdown fences if captured near the end.
        svg = re.sub(r"\s*```\s*$", "", svg)
        if not svg.lower().startswith("<?xml"):
            svg = '<?xml version="1.0" encoding="UTF-8"?>\n' + svg
        return svg

    @staticmethod
    def diagnose_raw(raw: str) -> str:
        raw = raw or ""
        lowered = raw.lower()
        if "<svg" in lowered and "</svg>" not in lowered:
            return "检测到 <svg> 开头但没有 </svg>，很可能是模型输出被截断；请提高 DEEPSEEK_SVG_MAX_TOKENS 或要求更简洁。"
        if "```" in raw and "<svg" not in lowered:
            return "模型可能输出了 markdown/说明文字，而不是 SVG。已保存原始响应供检查。"
        if not raw.strip():
            return "模型返回为空，可能是接口或模型参数问题。"
        return "已保存原始响应供检查。"

    @staticmethod
    def save_svg(svg: str, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(svg, encoding="utf-8")
        return path
