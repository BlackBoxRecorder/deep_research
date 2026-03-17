"""Content Fetcher Agent - fetches and parses web content."""

from ..models.schemas import ContentItem, SearchResult
from ..tools.content_parser import fetch_multiple
from .base import BaseAgent


class ContentFetcherAgent(BaseAgent):
    """Agent that fetches and parses content from URLs."""

    def __init__(self, max_concurrent: int = 5, min_score: int = 50, logger=None):
        super().__init__(None, logger)
        self.max_concurrent = max_concurrent
        self.min_score = min_score

    async def run(self, search_results: list[SearchResult]) -> list[ContentItem]:
        """Fetch content from search results.

        Args:
            search_results: List of search results

        Returns:
            List of successfully fetched content items
        """
        # Extract unique URLs
        urls = []
        seen = set()
        for result in search_results:
            url_str = str(result.url)
            if url_str not in seen:
                seen.add(url_str)
                urls.append(url_str)

        self.log_start(
            total_urls=len(urls),
            max_concurrent=self.max_concurrent,
        )

        # Fetch content concurrently
        contents = await fetch_multiple(urls, max_concurrent=self.max_concurrent)

        # Log fetched content titles
        if self.logger:
            for content in contents:
                self.logger.log_fetch(
                    title=content.title, url=str(content.url), content_length=len(content.content)
                )

        self.log_end(
            status="completed",
            successful=len(contents),
            failed=len(urls) - len(contents),
        )

        return contents

    async def fetch_single(self, url: str) -> ContentItem | None:
        """Fetch a single URL.

        Args:
            url: URL to fetch

        Returns:
            ContentItem or None if failed
        """
        from ..tools.content_parser import fetch_and_parse

        return await fetch_and_parse(url)
