"""Small session-state adapter used by the Streamlit frontend."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class FrontendSession:
    original_prompt: str = ""
    final_prompt: str = ""
    mode: str = ""
    svg_path: str = ""
    svg_content: str = ""
    display_name: str = ""
    preset_name: str = ""
    is_preset: bool = False
    revision_history: list[str] = field(default_factory=list)
    logs: list[str] = field(default_factory=list)


class SessionManager:
    """Initialize and update Streamlit's dict-like session state."""

    KEY = "svg_agent_frontend"

    @classmethod
    def get(cls, state) -> FrontendSession:
        if cls.KEY not in state:
            state[cls.KEY] = FrontendSession()
        return state[cls.KEY]

    @classmethod
    def update_from_result(cls, state, result, original_prompt: str | None = None) -> FrontendSession:
        session = cls.get(state)
        if original_prompt is not None:
            session.original_prompt = original_prompt
        session.final_prompt = result.final_prompt
        session.mode = result.mode
        session.svg_path = str(result.svg_path)
        session.svg_content = result.svg_content
        session.display_name = result.display_name
        session.preset_name = result.preset_name
        session.is_preset = result.mode == "preset"
        session.logs.extend(result.logs)
        return session

    @classmethod
    def append_revision(cls, state, revision_prompt: str) -> FrontendSession:
        session = cls.get(state)
        if revision_prompt.strip():
            session.revision_history.append(revision_prompt.strip())
        return session

    @classmethod
    def clear(cls, state) -> None:
        state[cls.KEY] = FrontendSession()
