"""Tools for the deep research agent."""

from .duckduckgo import duckduckgo_search
from .content_parser import fetch_and_parse, parse_html_to_markdown
from .source_scorer import score_source, get_domain_reputation

__all__ = [
    "duckduckgo_search",
    "fetch_and_parse",
    "parse_html_to_markdown",
    "score_source",
    "get_domain_reputation",
]
