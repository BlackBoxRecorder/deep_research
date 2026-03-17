"""Content fetching and parsing tools."""

import asyncio
from typing import Any
from urllib.parse import urlparse

import httpx
import trafilatura
from markdownify import markdownify as md

from ..models.schemas import ContentItem


async def fetch_url(url: str, timeout: float = 30.0) -> str | None:
    """Fetch URL content asynchronously.

    Args:
        url: The URL to fetch
        timeout: Request timeout in seconds

    Returns:
        HTML content or None if failed
    """
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.text
    except Exception:
        return None


def parse_with_trafilatura(html: str, url: str) -> ContentItem | None:
    """Parse HTML using trafilatura for best content extraction.

    Args:
        html: Raw HTML content
        url: Source URL

    Returns:
        ContentItem or None if parsing failed
    """
    try:
        result = trafilatura.extract(
            html,
            url=url,
            output_format="json",
            with_metadata=True,
            include_comments=False,
        )

        if not result:
            return None

        data: dict[str, Any] = result  # type: ignore

        return ContentItem(
            url=url,
            title=data.get("title", "Untitled"),
            content=data.get("text", ""),
            metadata={
                "author": data.get("author"),
                "date": data.get("date"),
                "extraction_method": "trafilatura",
            },
        )
    except Exception:
        return None


def parse_with_markdownify(html: str, url: str) -> ContentItem | None:
    """Fallback HTML to Markdown conversion using markdownify.

    Args:
        html: Raw HTML content
        url: Source URL

    Returns:
        ContentItem or None if parsing failed
    """
    try:
        # Extract title from HTML
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")
        title = soup.title.string if soup.title else "Untitled"

        # Convert to markdown
        markdown = md(html, heading_style="ATX")

        return ContentItem(
            url=url,
            title=title.strip() if title else "Untitled",
            content=markdown,
            metadata={"extraction_method": "markdownify"},
        )
    except Exception:
        return None


async def fetch_and_parse(url: str) -> ContentItem | None:
    """Fetch and parse content from a URL.

    Tries trafilatura first for best extraction, falls back to markdownify.

    Args:
        url: The URL to fetch and parse

    Returns:
        ContentItem or None if both methods failed
    """
    html = await fetch_url(url)
    if not html:
        print(f"Failed to fetch {url}")
        return None

    # Try trafilatura first (better extraction)
    content = parse_with_trafilatura(html, url)
    if content:
        return content

    # Fallback to markdownify
    return parse_with_markdownify(html, url)


def parse_html_to_markdown(html: str, url: str = "") -> str:
    """Convert HTML to markdown.

    Args:
        html: Raw HTML content
        url: Optional source URL for context

    Returns:
        Markdown string
    """
    # Try trafilatura first
    result = trafilatura.extract(html, output_format="markdown")
    if result:
        return str(result)

    # Fallback to markdownify
    return md(html, heading_style="ATX")


async def fetch_multiple(urls: list[str], max_concurrent: int = 5) -> list[ContentItem]:
    """Fetch multiple URLs concurrently with rate limiting.

    Args:
        urls: List of URLs to fetch
        max_concurrent: Maximum concurrent requests

    Returns:
        List of successfully fetched ContentItems
    """
    semaphore = asyncio.Semaphore(max_concurrent)
    results: list[ContentItem] = []

    async def fetch_with_limit(url: str) -> ContentItem | None:
        async with semaphore:
            result = await fetch_and_parse(url)
            # Small delay to be polite
            await asyncio.sleep(0.5)
            return result

    tasks = [fetch_with_limit(url) for url in urls]
    completed = await asyncio.gather(*tasks, return_exceptions=True)

    for item in completed:
        if isinstance(item, ContentItem):
            results.append(item)

    return results
