"""OpenAI adapter."""

from openai import OpenAI
from hara.ai.adapters.base import LLMAdapter
from hara.config import settings


class OpenAIAdapter(LLMAdapter):
    """OpenAI GPT adapter."""

    def __init__(self):
        kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        self.client = OpenAI(**kwargs)

    async def generate(self, system_prompt: str, user_prompt: str, response_format: dict | None = None) -> str:
        """Generate response from OpenAI with streaming."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        kwargs = {"model": "gpt-5.2", "messages": messages, "stream": True}
        if response_format:
            kwargs["response_format"] = response_format

        stream = self.client.chat.completions.create(**kwargs)

        full_response = []
        for chunk in stream:
            if chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                print(content, end="", flush=True)
                full_response.append(content)

        print()  # New line after streaming
        return "".join(full_response)

    def generate_sync(self, system_prompt: str, user_prompt: str) -> str:
        """Synchronous generate for testing."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        response = self.client.chat.completions.create(model="gpt-5.2", messages=messages)
        return response.choices[0].message.content
