"""Route known course examples to already-generated standalone SVG files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from config import settings


@dataclass(frozen=True)
class PresetMatch:
    """Result returned when a user prompt matches one of the five examples."""

    name: str
    display_name: str
    svg_path: Path
    reason: str
    exists: bool


class PresetRouter:
    """Detect the five required examples without calling the model again."""

    PRESETS = {
        "llm_principle": {
            "display": "大语言模型的基本原理",
            "exact": ["大语言模型的基本原理", "大语言模型原理", "llm principle", "large language model principle"],
            "keywords": [["大语言模型"], ["llm"], ["large", "language", "model"], ["token", "transformer"]],
        },
        "word_embedding": {
            "display": "通俗易懂地解释词向量（Word Embedding）的基本概念",
            "exact": ["通俗易懂地解释词向量（word embedding）的基本概念", "解释词向量", "word embedding"],
            "keywords": [["词向量"], ["word", "embedding"], ["语义", "向量"], ["embedding"]],
        },
        "sysu_history": {
            "display": "中山大学的发展历程",
            "exact": ["中山大学的发展历程", "中山大学历史", "sysu history"],
            "keywords": [["中山大学", "发展"], ["中山大学", "历史"], ["sysu"], ["sun", "yat", "sen", "university"]],
        },
        "coffee_chain": {
            "display": "从一颗咖啡豆到一杯咖啡的完整生产链",
            "exact": [
                "绘制svg流程图展示从一颗咖啡豆到一杯咖啡的完整生产链种植采摘烘焙研磨冲煮",
                "咖啡豆到咖啡", "coffee bean to coffee",
            ],
            "keywords": [["咖啡豆", "咖啡"], ["种植", "采摘", "烘焙", "研磨", "冲煮"], ["coffee", "bean"], ["roast", "brew"]],
        },
        "video_ratio": {
            "display": "YouTube / TikTok / Kuaishou 视频数量关系",
            "exact": ["youtube has 10 times more videos than tiktok tiktok has 2 times more than kuaishou"],
            "keywords": [["youtube", "tiktok", "kuaishou"], ["youtube", "tiktok"], ["比例", "youtube"], ["数量关系", "tiktok"]],
        },
    }

    def __init__(self, svg_dir: Path | None = None) -> None:
        self.svg_dir = svg_dir or settings.project_root / "outputs" / "svg"

    def match(self, text: str) -> PresetMatch | None:
        normalized = self._normalize(text)
        if not normalized:
            return None

        # 1) exact / normalized exact match
        for name, meta in self.PRESETS.items():
            for candidate in meta["exact"]:
                if normalized == self._normalize(candidate):
                    return self._make_match(name, "精确命中预设题目")

        # 2) containment match after removing whitespace and punctuation
        for name, meta in self.PRESETS.items():
            for candidate in meta["exact"]:
                norm_candidate = self._normalize(candidate)
                if norm_candidate and (norm_candidate in normalized or normalized in norm_candidate):
                    return self._make_match(name, "归一化文本命中预设题目")

        # 3) conservative keyword match
        lowered = text.lower()
        compact = normalized.lower()
        for name, meta in self.PRESETS.items():
            for keyword_group in meta["keywords"]:
                if all(self._normalize(keyword).lower() in compact or keyword.lower() in lowered for keyword in keyword_group):
                    return self._make_match(name, "关键词命中预设题目")
        return None

    @staticmethod
    def _normalize(text: str) -> str:
        text = text.strip().lower()
        text = text.replace("（", "(").replace("）", ")")
        return re.sub(r"[\s\r\n\t，。、“”‘’：:；;,.!！?？()（）\-/|_]+", "", text)

    def _make_match(self, name: str, reason: str) -> PresetMatch:
        path = self.svg_dir / f"{name}.svg"
        return PresetMatch(
            name=name,
            display_name=str(self.PRESETS[name]["display"]),
            svg_path=path,
            reason=reason,
            exists=path.exists(),
        )
