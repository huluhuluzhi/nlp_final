"""Rule-based intent classifier; deterministic and sufficient for four classes."""

from __future__ import annotations


class IntentAgent:
    RULES = (
        ("ratio_chart", ("比例", "倍", "times more", "ratio", "数量关系")),
        ("timeline", ("发展历程", "历史", "时间线", "timeline", "history")),
        ("flowchart", ("流程", "生产链", "步骤", "from ", " to ", "pipeline")),
        ("concept", ("解释", "原理", "概念", "what is", "how does")),
    )

    def classify(self, prompt: str) -> str:
        lowered = prompt.lower()
        for diagram_type, keywords in self.RULES:
            if any(keyword in lowered for keyword in keywords):
                return diagram_type
        return "concept"
