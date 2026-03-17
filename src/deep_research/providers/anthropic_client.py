"""Anthropic Claude LLM client."""

import os

import anthropic

from .base import LLMClient, LLMMessage, LLMResponse


class AnthropicClient(LLMClient):
    """Anthropic Claude API client."""

    def __init__(self, model: str | None = None, api_key: str | None = None):
        super().__init__(model, api_key)
        self.model = model or "claude-3-5-haiku-20241022"
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")

        if not self.api_key:
            raise ValueError("Anthropic API key required. Set ANTHROPIC_API_KEY env var.")

        self.client = anthropic.AsyncAnthropic(api_key=self.api_key)
        self.sync_client = anthropic.Anthropic(api_key=self.api_key)

    async def complete(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Async completion with Claude."""
        # Separate system message
        system_content = None
        user_messages = []

        for m in messages:
            if m.role == "system":
                system_content = m.content
            else:
                user_messages.append({"role": m.role, "content": m.content})

        response = await self.client.messages.create(
            model=self.model,
            system=system_content or "",
            messages=user_messages,  # type: ignore
            temperature=temperature,
            max_tokens=max_tokens or 4096,
        )

        return LLMResponse(
            content=response.content[0].text if response.content else "",
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }
            if response.usage
            else None,
            raw_response=response,
        )

    def complete_sync(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Sync completion with Claude."""
        # Separate system message
        system_content = None
        user_messages = []

        for m in messages:
            if m.role == "system":
                system_content = m.content
            else:
                user_messages.append({"role": m.role, "content": m.content})

        response = self.sync_client.messages.create(
            model=self.model,
            system=system_content or "",
            messages=user_messages,  # type: ignore
            temperature=temperature,
            max_tokens=max_tokens or 4096,
        )

        return LLMResponse(
            content=response.content[0].text if response.content else "",
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }
            if response.usage
            else None,
            raw_response=response,
        )
