"""Rule-first self-feedback repair for common structural mistakes."""

from __future__ import annotations

from difflib import get_close_matches

from schemas import DiagramSpec


class RepairAgent:
    def repair(self, spec: DiagramSpec, issues: list[str], prompt: str = "") -> tuple[DiagramSpec, list[str]]:
        repaired = spec.model_copy(deep=True)
        actions: list[str] = []

        if not repaired.title.strip():
            repaired.title = prompt.strip()[:60] or repaired.diagram_type.replace("_", " ").title()
            actions.append("filled missing title")

        # Rename duplicates and update references deterministically.
        seen: dict[str, int] = {}
        for obj in [*repaired.nodes, *repaired.timeline_events, *repaired.ratio_items, *repaired.concept_blocks]:
            if not obj.id:
                continue
            seen[obj.id] = seen.get(obj.id, 0) + 1
            if seen[obj.id] > 1:
                old = obj.id
                obj.id = f"{old}_{seen[old]}"
                actions.append(f"renamed duplicate id {old} to {obj.id}")

        valid_ids = repaired.content_ids()
        valid_set = set(valid_ids)
        fixed_steps = []
        for step in repaired.animation_plan:
            if step.target_id in valid_set:
                fixed_steps.append(step)
                continue
            closest = get_close_matches(step.target_id, valid_ids, n=1, cutoff=0.65)
            if closest:
                actions.append(f"retargeted animation {step.target_id} to {closest[0]}")
                step.target_id = closest[0]
                fixed_steps.append(step)
            else:
                actions.append(f"removed animation with missing target {step.target_id}")
        repaired.animation_plan = fixed_steps
        return repaired, actions
