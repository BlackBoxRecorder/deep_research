"""Workflow state management for deep research."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .schemas import ContentItem, ResearchFinding, SearchResult, SourceScore, SubQuestion


@dataclass
class ResearchState:
    """Maintains state throughout the research workflow."""

    # Configuration
    topic: str = ""
    max_iterations: int = 3
    current_depth: int = 0

    # Progress tracking
    iteration: int = 0
    status: str = "initialized"  # initialized, planning, searching, analyzing, complete

    # Research artifacts
    sub_questions: list[SubQuestion] = field(default_factory=list)
    search_results: list[SearchResult] = field(default_factory=list)
    fetched_content: list[ContentItem] = field(default_factory=list)
    source_scores: dict[str, SourceScore] = field(default_factory=dict)
    findings: list[ResearchFinding] = field(default_factory=list)
    new_leads: list[str] = field(default_factory=list)

    # Metadata
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def has_new_leads(self) -> bool:
        """Check if there are new leads to explore."""
        return len(self.new_leads) > 0 and self.current_depth < self.max_iterations

    @property
    def duration_seconds(self) -> float:
        """Calculate research duration."""
        end = self.completed_at or datetime.utcnow()
        return (end - self.started_at).total_seconds()

    def add_error(self, error: str) -> None:
        """Add an error to the state."""
        self.errors.append(f"[{datetime.utcnow().isoformat()}] {error}")

    def to_dict(self) -> dict[str, Any]:
        """Convert state to dictionary for serialization."""
        return {
            "topic": self.topic,
            "max_iterations": self.max_iterations,
            "current_depth": self.current_depth,
            "iteration": self.iteration,
            "status": self.status,
            "sub_questions_count": len(self.sub_questions),
            "search_results_count": len(self.search_results),
            "findings_count": len(self.findings),
            "duration_seconds": self.duration_seconds,
            "has_errors": len(self.errors) > 0,
        }
