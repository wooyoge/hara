"""Claude adapter."""

from anthropic import Anthropic
from hara.ai.adapters.base import LLMAdapter
from hara.config import settings


class ClaudeAdapter(LLMAdapter):
    """Anthropic Claude adapter."""

    def __init__(self):
        kwargs = {"api_key": settings.anthropic_api_key}
        if settings.anthropic_base_url:
            kwargs["base_url"] = settings.anthropic_base_url
        self.client = Anthropic(**kwargs)

    async def generate(self, system_prompt: str, user_prompt: str, response_format: dict | None = None) -> str:
        """Generate response from Claude with streaming."""
        full_response = []

        with self.client.messages.stream(
            model="claude-sonnet-4-5-20250929",
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        ) as stream:
            for text in stream.text_stream:
                full_response.append(text)
        return "".join(full_response)

    def generate_sync(self, system_prompt: str, user_prompt: str) -> str:
        """Synchronous generate for testing."""
        response = self.client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return response.content[0].text
