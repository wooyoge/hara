"""Base LLM adapter interface."""

from abc import ABC, abstractmethod


class LLMAdapter(ABC):
    """Abstract interface for LLM providers."""

    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str, response_format: dict | None = None) -> str:
        """Generate response from LLM."""
        pass
