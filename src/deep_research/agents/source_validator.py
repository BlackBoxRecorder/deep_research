"""Source Validator Agent - validates source credibility."""

from ..models.schemas import ContentItem, SearchResult, SourceScore
from ..tools.source_scorer import score_source
from .base import BaseAgent


class SourceValidatorAgent(BaseAgent):
    """Agent that validates and scores sources."""

    def __init__(self, min_score: int = 50, logger=None):
        super().__init__(None, logger)
        self.min_score = min_score

    async def run(
        self,
        contents: list[ContentItem],
        search_results: list[SearchResult],
    ) -> dict[str, SourceScore]:
        """Validate and score all sources.

        Args:
            contents: Fetched content items
            search_results: Original search results

        Returns:
            Dictionary mapping URLs to source scores
        """
        scores: dict[str, SourceScore] = {}

        # Score fetched content
        for content in contents:
            url_str = str(content.url)
            score = score_source(content, url_str)
            scores[url_str] = score

        # Score search results that couldn't be fetched
        fetched_urls = {str(c.url) for c in contents}
        for result in search_results:
            url_str = str(result.url)
            if url_str not in fetched_urls:
                # Score without content (lower confidence)
                score = score_source(None, url_str)
                scores[url_str] = score

        return scores

    def filter_by_score(
        self,
        scores: dict[str, SourceScore],
        min_score: int | None = None,
    ) -> list[str]:
        """Filter URLs by minimum score.

        Args:
            scores: Source scores dictionary
            min_score: Minimum score threshold

        Returns:
            List of URLs meeting the threshold
        """
        threshold = min_score or self.min_score
        return [url for url, score in scores.items() if score.score >= threshold]
