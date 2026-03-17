"""Search Executor Agent - performs web searches."""

from ..config import get_settings
from ..models.schemas import SearchResult, SubQuestion
from ..tools.duckduckgo import duckduckgo_search, search_with_fallback
from ..tools.tavily import tavily_search_async
from .base import BaseAgent


class SearchExecutorAgent(BaseAgent):
    """Agent that executes web searches."""

    def __init__(self, max_results: int = 5, logger=None):
        super().__init__(None, logger)
        self.max_results = max_results
        self.settings = get_settings()

    async def run(
        self,
        sub_questions: list[SubQuestion],
        additional_queries: list[str] | None = None,
    ) -> list[SearchResult]:
        """Execute searches for sub-questions.

        Args:
            sub_questions: List of sub-questions to search for
            additional_queries: Additional search queries

        Returns:
            Combined list of unique search results
        """
        self.log_start(
            sub_questions=[sq.question for sq in sub_questions],
            additional_queries=additional_queries,
        )

        # Build queries from sub-questions
        queries: list[str] = []
        for sq in sub_questions:
            # Use the question itself as a query
            queries.append(sq.question)
            # Add keyword-based queries
            if sq.keywords:
                keyword_query = " ".join(sq.keywords[:5])
                queries.append(keyword_query)

        # Add any additional queries
        if additional_queries:
            queries.extend(additional_queries)

        # Execute searches based on configured provider
        if self.settings.search_provider == "tavily":
            results = await self._search_with_tavily(queries)
        else:
            results = search_with_fallback(queries, max_results=self.max_results)

        # Log each query's results
        if self.logger:
            for query in queries:
                query_results = [
                    {"title": r.title, "url": str(r.url), "snippet": r.snippet}
                    for r in results
                    if query.lower() in r.title.lower() or query.lower() in r.snippet.lower()
                ]
                if query_results:
                    self.logger.log_search(query, query_results)

        self.log_end(
            status="completed",
            total_results=len(results),
            unique_queries=len(queries),
        )

        return results

    async def _search_with_tavily(self, queries: list[str]) -> list[SearchResult]:
        """Search using Tavily API.

        Args:
            queries: List of search queries

        Returns:
            Combined list of unique search results
        """
        if not self.settings.tavily_api_key:
            raise ValueError(
                "Tavily API key is required when using Tavily search provider. "
                "Set TAVILY_API_KEY in your environment or .env file."
            )

        all_results: list[SearchResult] = []
        seen_urls: set[str] = set()

        for query in queries:
            try:
                results = await tavily_search_async(
                    query=query,
                    api_key=self.settings.tavily_api_key,
                    max_results=self.max_results,
                    search_depth=self.settings.tavily_search_depth,
                    include_answer=self.settings.tavily_include_answer,
                    include_raw_content=self.settings.tavily_include_raw_content,
                )
                for result in results:
                    url_str = str(result.url)
                    if url_str not in seen_urls:
                        seen_urls.add(url_str)
                        all_results.append(result)
            except Exception:
                # Continue with next query on failure
                continue

        return all_results

    async def search_single(self, query: str) -> list[SearchResult]:
        """Execute a single search query.

        Args:
            query: Search query

        Returns:
            List of search results
        """
        if self.settings.search_provider == "tavily":
            if not self.settings.tavily_api_key:
                raise ValueError(
                    "Tavily API key is required when using Tavily search provider. "
                    "Set TAVILY_API_KEY in your environment or .env file."
                )
            return await tavily_search_async(
                query=query,
                api_key=self.settings.tavily_api_key,
                max_results=self.max_results,
                search_depth=self.settings.tavily_search_depth,
                include_answer=self.settings.tavily_include_answer,
                include_raw_content=self.settings.tavily_include_raw_content,
            )
        return duckduckgo_search(query, max_results=self.max_results)
