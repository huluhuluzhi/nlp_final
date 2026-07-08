"""Serialize validated storyboard stages for the browser animation controller."""

from __future__ import annotations

from schemas import DiagramSpec


class AnimationAgent:
    def build_config(self, spec: DiagramSpec) -> dict:
        stages = [
            {
                "stage": step.stage,
                "target_id": step.target_id,
                "effect": step.effect,
                "duration": step.duration,
                "explanation": step.explanation,
            }
            for step in sorted(spec.animation_plan, key=lambda item: item.stage)
        ]
        return {
            "stages": stages,
            "interaction": spec.interaction.model_dump(),
        }
