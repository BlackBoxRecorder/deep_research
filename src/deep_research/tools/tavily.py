"""Tavily search tool."""

import os
from typing import Any

from tavily import AsyncTavilyClient, TavilyClient

from ..models.schemas import SearchResult


def _get_proxies() -> dict[str, str] | None:
    """Get proxy configuration from environment variables.

    Returns:
        Dictionary with proxy settings or None if not configured
    """
    proxy_url = os.getenv("TAVILY_PROXY_URL")
    if proxy_url:
        return {
            "http://": proxy_url,
            "https://": proxy_url,
        }
    return None


def tavily_search(
    query: str,
    api_key: str,
    max_results: int = 10,
    search_depth: str = "basic",
    include_answer: bool = False,
    include_raw_content: bool = False,
    include_images: bool = False,
) -> list[SearchResult]:
    """Search using Tavily API and return structured results.

    Args:
        query: The search query string
        api_key: Tavily API key
        max_results: Maximum number of results to return (1-20)
        search_depth: Search depth - "basic" or "advanced"
        include_answer: Whether to include an AI-generated answer
        include_raw_content: Whether to include raw HTML content
        include_images: Whether to include images in results

    Returns:
        List of SearchResult objects
    """
    results: list[SearchResult] = []

    try:
        proxies = _get_proxies()
        client = TavilyClient(api_key=api_key, proxies=proxies)

        response = client.search(
            query=query,
            max_results=max_results,
            search_depth=search_depth,
            include_answer=include_answer,
            include_raw_content=include_raw_content,
            include_images=include_images,
        )

        # Parse search results
        for r in response.get("results", []):
            try:
                result = SearchResult(
                    title=r.get("title", "Untitled"),
                    url=r.get("url", ""),
                    snippet=r.get("content", ""),
                    source="tavily",
                )
                results.append(result)
            except Exception:
                # Skip invalid results
                continue

    except Exception as e:
        raise RuntimeError(f"Tavily search failed: {e}") from e

    return results


async def tavily_search_async(
    query: str,
    api_key: str,
    max_results: int = 10,
    search_depth: str = "basic",
    include_answer: bool = False,
    include_raw_content: bool = False,
    include_images: bool = False,
) -> list[SearchResult]:
    """Async search using Tavily API and return structured results.

    Args:
        query: The search query string
        api_key: Tavily API key
        max_results: Maximum number of results to return (1-20)
        search_depth: Search depth - "basic" or "advanced"
        include_answer: Whether to include an AI-generated answer
        include_raw_content: Whether to include raw HTML content
        include_images: Whether to include images in results

    Returns:
        List of SearchResult objects
    """
    results: list[SearchResult] = []

    try:
        proxies = _get_proxies()
        client = AsyncTavilyClient(api_key=api_key, proxies=proxies)

        response = await client.search(
            query=query,
            max_results=max_results,
            search_depth=search_depth,
            include_answer=include_answer,
            include_raw_content=include_raw_content,
            include_images=include_images,
        )

        # Parse search results
        for r in response.get("results", []):
            try:
                result = SearchResult(
                    title=r.get("title", "Untitled"),
                    url=r.get("url", ""),
                    snippet=r.get("content", ""),
                    source="tavily",
                )
                results.append(result)
            except Exception:
                # Skip invalid results
                continue

    except Exception as e:
        raise RuntimeError(f"Tavily search failed: {e}") from e

    return results


def tavily_extract(
    urls: list[str],
    api_key: str,
    extract_depth: str = "basic",
    include_images: bool = False,
) -> dict[str, Any]:
    """Extract content from URLs using Tavily Extract API.

    Args:
        urls: List of URLs to extract content from
        api_key: Tavily API key
        extract_depth: Extraction depth - "basic" or "advanced"
        include_images: Whether to include images in extraction

    Returns:
        Dictionary containing extracted content and metadata
    """
    try:
        proxies = _get_proxies()
        client = TavilyClient(api_key=api_key, proxies=proxies)

        response = client.extract(
            urls=urls,
            extract_depth=extract_depth,
            include_images=include_images,
        )

        return response

    except Exception as e:
        raise RuntimeError(f"Tavily extract failed: {e}") from e


async def tavily_extract_async(
    urls: list[str],
    api_key: str,
    extract_depth: str = "basic",
    include_images: bool = False,
) -> dict[str, Any]:
    """Async extract content from URLs using Tavily Extract API.

    Args:
        urls: List of URLs to extract content from
        api_key: Tavily API key
        extract_depth: Extraction depth - "basic" or "advanced"
        include_images: Whether to include images in extraction

    Returns:
        Dictionary containing extracted content and metadata
    """
    try:
        proxies = _get_proxies()
        client = AsyncTavilyClient(api_key=api_key, proxies=proxies)

        response = await client.extract(
            urls=urls,
            extract_depth=extract_depth,
            include_images=include_images,
        )

        return response

    except Exception as e:
        raise RuntimeError(f"Tavily extract failed: {e}") from e


def tavily_crawl(
    url: str,
    api_key: str,
    max_depth: int = 1,
    max_breadth: int = 10,
    limit: int = 50,
    search_depth: str = "basic",
) -> dict[str, Any]:
    """Crawl a website using Tavily Crawl API.

    Args:
        url: Starting URL to crawl
        api_key: Tavily API key
        max_depth: Maximum crawl depth (1-3)
        max_breadth: Maximum pages to crawl per level (1-100)
        limit: Total maximum pages to crawl (1-1000)
        search_depth: Search depth - "basic" or "advanced"

    Returns:
        Dictionary containing crawl results
    """
    try:
        proxies = _get_proxies()
        client = TavilyClient(api_key=api_key, proxies=proxies)

        response = client.crawl(
            url=url,
            max_depth=max_depth,
            max_breadth=max_breadth,
            limit=limit,
            search_depth=search_depth,
        )

        return response

    except Exception as e:
        raise RuntimeError(f"Tavily crawl failed: {e}") from e


async def tavily_crawl_async(
    url: str,
    api_key: str,
    max_depth: int = 1,
    max_breadth: int = 10,
    limit: int = 50,
    search_depth: str = "basic",
) -> dict[str, Any]:
    """Async crawl a website using Tavily Crawl API.

    Args:
        url: Starting URL to crawl
        api_key: Tavily API key
        max_depth: Maximum crawl depth (1-3)
        max_breadth: Maximum pages to crawl per level (1-100)
        limit: Total maximum pages to crawl (1-1000)
        search_depth: Search depth - "basic" or "advanced"

    Returns:
        Dictionary containing crawl results
    """
    try:
        proxies = _get_proxies()
        client = AsyncTavilyClient(api_key=api_key, proxies=proxies)

        response = await client.crawl(
            url=url,
            max_depth=max_depth,
            max_breadth=max_breadth,
            limit=limit,
            search_depth=search_depth,
        )

        return response

    except Exception as e:
        raise RuntimeError(f"Tavily crawl failed: {e}") from e
