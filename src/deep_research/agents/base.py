"""Base agent class."""

from typing import Any

from ..providers.base import LLMClient
from ..utils.research_logger import ResearchLogger


class BaseAgent:
    """Base class for all agents."""

    def __init__(self, llm_client: LLMClient | None = None, logger: ResearchLogger | None = None):
        self.llm = llm_client
        self.logger = logger

    async def run(self, **kwargs: Any) -> Any:
        """Run the agent."""
        raise NotImplementedError

    def log_start(self, **inputs: Any) -> None:
        """Log agent start."""
        if self.logger:
            self.logger.start_agent(self.__class__.__name__, **inputs)

    def log_end(self, status: str = "completed", **outputs: Any) -> None:
        """Log agent end."""
        if self.logger:
            self.logger.end_agent(status, **outputs)
