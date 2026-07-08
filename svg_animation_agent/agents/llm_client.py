"""Optional OpenAI-compatible client for DeepSeek."""

from __future__ import annotations

from config import settings


class DeepSeekClient:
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
                max_retries=1,
            )
            self.available = True
        except (ImportError, TypeError):
            self.available = False

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        if not self.available or self.client is None:
            raise RuntimeError("DeepSeek client is unavailable")
        response = self.client.chat.completions.create(
            model=settings.deepseek_model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("DeepSeek returned an empty response")
        return content
