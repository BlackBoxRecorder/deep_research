"""DuckDuckGo search tool."""

from typing import Any

from ddgs import DDGS

from ..models.schemas import SearchResult


def duckduckgo_search(query: str, max_results: int = 5) -> list[SearchResult]:
    """Search DuckDuckGo and return structured results.

    Args:
        query: The search query string
        max_results: Maximum number of results to return (1-10)

    Returns:
        List of SearchResult objects
    """
    results: list[SearchResult] = []

    try:
        with DDGS() as ddgs:
            raw_results = list(ddgs.text(query, max_results=max_results))

        for r in raw_results:
            try:
                result = SearchResult(
                    title=r.get("title", "Untitled"),
                    url=r.get("href", ""),
                    snippet=r.get("body", ""),
                )
                results.append(result)
            except Exception:
                # Skip invalid results
                continue

    except Exception as e:
        # Return empty list on error, caller should handle
        raise RuntimeError(f"Search failed: {e}") from e

    return results


def search_with_fallback(queries: list[str], max_results: int = 5) -> list[SearchResult]:
    """Try multiple queries and combine unique results.

    Args:
        queries: List of search queries to try
        max_results: Maximum results per query

    Returns:
        Combined list of unique search results
    """
    all_results: list[SearchResult] = []
    seen_urls: set[str] = set()

    for query in queries:
        try:
            results = duckduckgo_search(query, max_results=max_results)
            for result in results:
                url_str = str(result.url)
                if url_str not in seen_urls:
                    seen_urls.add(url_str)
                    all_results.append(result)
        except Exception:
            # Continue with next query on failure
            continue

    return all_results
