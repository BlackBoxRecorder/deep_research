"""Alibaba Cloud Bailian (百炼) LLM client.

Bailian Platform provides OpenAI-compatible API endpoints.
Docs: https://help.aliyun.com/zh/model-studio/getting-started/
"""

import os

import openai

from .base import LLMClient, LLMMessage, LLMResponse


class BailianClient(LLMClient):
    """Alibaba Cloud Bailian API client.

    Uses OpenAI-compatible API. Requires BAILIAN_API_KEY for authentication.
    """

    DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
    ):
        super().__init__(model, api_key)
        # Default model: qwen-max (通义千问 Max)
        self.model = model or "qwen-max"
        self.api_key = api_key or os.getenv("BAILIAN_API_KEY")
        self.base_url = base_url or self.DEFAULT_BASE_URL

        if not self.api_key:
            raise ValueError(
                "Bailian API key required. Set BAILIAN_API_KEY env var. "
                "Get your API key from: https://bailian.console.aliyun.com/"
            )

        self.client = openai.AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )
        self.sync_client = openai.OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    async def complete(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Async completion with Bailian."""
        formatted = [{"role": m.role, "content": m.content} for m in messages]

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=formatted,  # type: ignore
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=response.model,
            usage={
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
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
        """Sync completion with Bailian."""
        formatted = [{"role": m.role, "content": m.content} for m in messages]

        response = self.sync_client.chat.completions.create(
            model=self.model,
            messages=formatted,  # type: ignore
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=response.model,
            usage={
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
            }
            if response.usage
            else None,
            raw_response=response,
        )
