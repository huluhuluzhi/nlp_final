"""Build explanatory, DOM-safe animation stages from validated content."""

from __future__ import annotations

from schemas import AnimationStep, DiagramSpec


class StoryboardAgent:
    def build(self, spec: DiagramSpec, force: bool = False) -> DiagramSpec:
        spec = spec.model_copy(deep=True)
        self._ensure_content_ids(spec)
        valid_ids = set(spec.content_ids())
        if spec.animation_plan and not force and all(step.target_id in valid_ids for step in spec.animation_plan):
            spec.animation_plan = sorted(spec.animation_plan, key=lambda step: step.stage)
            return spec

        steps: list[AnimationStep] = []
        stage = 1
        if spec.diagram_type == "flowchart":
            for index, node in enumerate(spec.nodes):
                steps.append(AnimationStep(stage=stage, target_id=node.id, effect="focus_highlight",
                                           explanation=f"{node.label}：{node.description}"))
                stage += 1
                if index < len(spec.edges):
                    edge = spec.edges[index]
                    steps.append(AnimationStep(stage=stage, target_id=f"edge_{edge.source}_{edge.target}",
                                               effect="path_draw", duration=0.55,
                                               explanation=edge.label or "连接到下一阶段"))
                    stage += 1
        elif spec.diagram_type == "timeline":
            for event in spec.timeline_events:
                steps.append(AnimationStep(stage=stage, target_id=event.id, effect="pop_in",
                                           explanation=f"{event.year}：{event.label}。{event.description}"))
                stage += 1
        elif spec.diagram_type == "ratio_chart":
            for item in spec.ratio_items:
                steps.append(AnimationStep(stage=stage, target_id=item.id, effect="ratio_grow", duration=0.85,
                                           explanation=f"{item.label} 的相对值为 {item.value:g}。{item.description}"))
                stage += 1
        else:
            for block in spec.concept_blocks:
                steps.append(AnimationStep(stage=stage, target_id=block.id, effect="focus_highlight",
                                           explanation=f"{block.label}：{block.description}"))
                stage += 1
        spec.animation_plan = steps
        return spec

    @staticmethod
    def _ensure_content_ids(spec: DiagramSpec) -> None:
        for index, event in enumerate(spec.timeline_events, 1):
            event.id = event.id or f"event_{index}"
        for index, item in enumerate(spec.ratio_items, 1):
            item.id = item.id or f"ratio_{index}"
        for index, block in enumerate(spec.concept_blocks, 1):
            block.id = block.id or f"concept_{index}"
