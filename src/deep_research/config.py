"""Configuration management for deep research."""

import os
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM Provider settings
    llm_provider: Literal["openai", "anthropic", "bailian"] = Field(
        default="openai",
        description="LLM provider to use (openai, anthropic, bailian)",
    )

    # OpenAI settings
    openai_api_key: str | None = Field(default=None)
    openai_model: str = Field(default="gpt-4o-mini")
    openai_base_url: str | None = Field(default=None)

    # Anthropic settings
    anthropic_api_key: str | None = Field(default=None)
    anthropic_model: str = Field(default="claude-3-5-haiku-20241022")

    # Alibaba Cloud Bailian settings
    bailian_api_key: str | None = Field(default=None)
    bailian_model: str = Field(default="qwen-max")
    bailian_base_url: str | None = Field(default=None)

    # Search Provider settings
    search_provider: Literal["duckduckgo", "tavily"] = Field(
        default="duckduckgo",
        description="Search provider to use (duckduckgo, tavily)",
    )

    # Tavily settings
    tavily_api_key: str | None = Field(default=None)
    tavily_search_depth: str = Field(default="basic")
    tavily_include_answer: bool = Field(default=False)
    tavily_include_raw_content: bool = Field(default=False)

    # Research settings
    max_depth: int = Field(default=3, ge=1, le=10)
    max_results_per_search: int = Field(default=5, ge=1, le=10)
    min_source_score: int = Field(default=50, ge=0, le=100)
    max_concurrent_fetches: int = Field(default=5, ge=1, le=20)

    # Output settings
    output_dir: str = Field(
        default="./output",
        description="Directory for saving research outputs",
    )

    @property
    def active_llm_client(self):
        """Get the configured LLM client."""
        if self.llm_provider == "anthropic":
            from .providers.anthropic_client import AnthropicClient

            return AnthropicClient(
                model=self.anthropic_model,
                api_key=self.anthropic_api_key,
            )
        elif self.llm_provider == "bailian":
            from .providers.bailian_client import BailianClient

            return BailianClient(
                model=self.bailian_model,
                api_key=self.bailian_api_key,
                base_url=self.bailian_base_url,
            )
        else:
            from .providers.openai_client import OpenAIClient

            return OpenAIClient(
                model=self.openai_model,
                api_key=self.openai_api_key,
                base_url=self.openai_base_url,
            )


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()
