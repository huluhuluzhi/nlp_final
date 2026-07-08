"""Cross-check storyboard stages against rendered DOM and browser config."""

from __future__ import annotations

import json
import re

from schemas import DiagramSpec


class AnimationValidator:
    CONFIG_PATTERN = re.compile(r"const animationConfig\s*=\s*(\{.*?\});\s*\n", re.DOTALL)

    def validate(self, html: str, spec: DiagramSpec) -> dict:
        errors: list[str] = []
        warnings: list[str] = []
        html_ids = set(re.findall(r'\bid=["\']([^"\']+)["\']', html))
        targets = [step.target_id for step in spec.animation_plan]
        missing = [target for target in targets if target not in html_ids]
        if missing:
            errors.append(f"animation targets missing from HTML: {', '.join(missing)}")

        config_stages = []
        match = self.CONFIG_PATTERN.search(html)
        if not match:
            errors.append("JavaScript animationConfig was not found")
        else:
            try:
                config_stages = json.loads(match.group(1)).get("stages", [])
            except json.JSONDecodeError as exc:
                errors.append(f"animationConfig JSON parse failed: {exc}")

        if not config_stages:
            errors.append("JavaScript stages array is empty")
        explanations = [stage.get("explanation", "") for stage in config_stages]
        if len(explanations) != len(config_stages):
            errors.append("stage explanation count does not match stages")
        if any(not text.strip() for text in explanations):
            warnings.append("one or more animation stages have empty explanations")

        valid_count = len(targets) - len(missing)
        completion_rate = valid_count / len(targets) if targets else 0.0
        return {
            "valid": not errors,
            "targets_valid": not missing,
            "stage_completion_rate": round(completion_rate, 4),
            "errors": errors,
            "warnings": warnings,
            "missing_targets": missing,
            "stage_count": len(config_stages),
        }
