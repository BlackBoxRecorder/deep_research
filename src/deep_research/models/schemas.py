"""Pydantic schemas for data models."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class Priority(str, Enum):
    """Priority levels for sub-questions."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SearchResult(BaseModel):
    """A single search result."""

    title: str = Field(description="Title of the search result")
    url: HttpUrl = Field(description="URL of the result")
    snippet: str = Field(description="Snippet/summary of the content")
    source: str = Field(default="duckduckgo", description="Search engine used")


class ContentItem(BaseModel):
    """Fetched and processed content from a URL."""

    url: HttpUrl = Field(description="Source URL")
    title: str = Field(description="Page title")
    content: str = Field(description="Extracted markdown content")
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SourceScore(BaseModel):
    """Credibility score for a source."""

    url: HttpUrl = Field(description="Source URL")
    score: int = Field(ge=0, le=100, description="Credibility score 0-100")
    factors: dict[str, float] = Field(default_factory=dict, description="Scoring factors")
    reasoning: str = Field(description="Explanation for the score")


class SubQuestion(BaseModel):
    """A sub-question generated from the main topic."""

    id: str = Field(description="Unique identifier")
    question: str = Field(description="The sub-question text")
    priority: Priority = Field(default=Priority.MEDIUM)
    keywords: list[str] = Field(default_factory=list)
    answered: bool = Field(default=False)
    findings: list[str] = Field(default_factory=list)


class ResearchFinding(BaseModel):
    """A single finding from research."""

    id: str = Field(description="Unique identifier")
    content: str = Field(description="The finding content")
    sources: list[HttpUrl] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    related_questions: list[str] = Field(default_factory=list)
    discovered_at: datetime = Field(default_factory=datetime.utcnow)


class ResearchReport(BaseModel):
    """Final research report."""

    topic: str = Field(description="Original research topic")
    summary: str = Field(description="Executive summary")
    sections: list[dict[str, Any]] = Field(default_factory=list)
    findings: list[ResearchFinding] = Field(default_factory=list)
    sources: list[dict[str, Any]] = Field(default_factory=list)
    mermaid_diagram: str = Field(default="", description="Research process visualization")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    iterations: int = Field(default=0, description="Number of research iterations")

    def to_markdown(self) -> str:
        """Convert report to markdown format with source citations."""
        lines = [
            f"# Research Report: {self.topic}",
            "",
            f"*Generated: {self.generated_at.strftime('%Y-%m-%d %H:%M')}*",
            f"*Research iterations: {self.iterations}*",
            "",
            "## Executive Summary",
            "",
            self.summary,
            "",
        ]

        if self.sections:
            lines.extend(["## Detailed Findings", ""])
            for section in self.sections:
                lines.extend(
                    [
                        f"### {section.get('title', 'Untitled')}",
                        "",
                        section.get("content", ""),
                        "",
                    ]
                )

        if self.findings:
            lines.extend(["## Key Findings with Sources", ""])
            for i, finding in enumerate(self.findings, 1):
                # Truncate long content for the header
                preview = (
                    finding.content[:100] + "..." if len(finding.content) > 100 else finding.content
                )
                lines.append(f"### {i}. {preview}")
                lines.append("")
                lines.append(finding.content)
                lines.append("")
                lines.append(f"**Confidence:** {finding.confidence:.0%}")
                lines.append("")
                if finding.sources:
                    lines.append("**Sources:**")
                    for source in finding.sources:
                        lines.append(f"- [{source}]({source})")
                    lines.append("")
            lines.append("")

        if self.sources:
            lines.extend(["## All Sources", ""])
            for i, source in enumerate(self.sources, 1):
                url = source.get("url", "")
                score = source.get("score", 0)
                reasoning = source.get("reasoning", "")
                lines.append(f"{i}. [{url}]({url})")
                lines.append(f"   - Credibility Score: {score}/100")
                if reasoning:
                    lines.append(f"   - Reasoning: {reasoning}")
            lines.append("")

        if self.mermaid_diagram:
            lines.extend(
                [
                    "## Research Process",
                    "",
                    "```mermaid",
                    self.mermaid_diagram,
                    "```",
                    "",
                ]
            )

        return "\n".join(lines)
