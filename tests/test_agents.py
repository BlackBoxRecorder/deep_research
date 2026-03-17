"""Tests for agent implementations."""

import pytest

from deep_research.models.schemas import Priority, SubQuestion
from deep_research.tools.duckduckgo import duckduckgo_search
from deep_research.tools.source_scorer import get_domain_reputation, score_source


class TestDuckDuckGoSearch:
    """Test DuckDuckGo search functionality."""

    def test_basic_search(self):
        """Test basic search returns results (may fail if rate limited)."""
        try:
            results = duckduckgo_search("Python programming", max_results=3)
        except RuntimeError as e:
            # Skip test if search fails (e.g., rate limiting)
            pytest.skip(f"Search failed: {e}")

        assert isinstance(results, list)
        if results:  # Results may be empty due to rate limiting
            assert all(hasattr(r, "title") for r in results)
            assert all(hasattr(r, "url") for r in results)
            assert all(hasattr(r, "snippet") for r in results)

    def test_empty_query_raises_error(self):
        """Test empty query raises error."""
        with pytest.raises(Exception):
            duckduckgo_search("")


class TestSourceScorer:
    """Test source credibility scoring."""

    def test_tier_1_domain(self):
        """Test tier 1 domain scoring."""
        score, reasoning = get_domain_reputation("arxiv.org")
        assert score >= 90
        assert "Tier 1" in reasoning

    def test_tier_2_domain(self):
        """Test tier 2 domain scoring."""
        score, reasoning = get_domain_reputation("forbes.com")
        assert score >= 50
        assert "Tier 2" in reasoning

    def test_unknown_domain(self):
        """Test unknown domain scoring."""
        score, reasoning = get_domain_reputation("unknown-blog.xyz")
        assert score < 50
        assert "Unknown" in reasoning


class TestModels:
    """Test data models."""

    def test_sub_question_creation(self):
        """Test SubQuestion model."""
        sq = SubQuestion(
            id="q1",
            question="What is AI?",
            priority=Priority.HIGH,
            keywords=["AI", "artificial intelligence"],
        )
        assert sq.id == "q1"
        assert sq.priority == Priority.HIGH
        assert not sq.answered

    def test_priority_enum(self):
        """Test Priority enum values."""
        assert Priority.HIGH == "high"
        assert Priority.MEDIUM == "medium"
        assert Priority.LOW == "low"


class TestWorkflow:
    """Test workflow components."""

    def test_research_state_creation(self):
        """Test ResearchState dataclass."""
        from deep_research.models.state import ResearchState

        state = ResearchState(
            topic="Test topic",
            max_iterations=3,
        )
        assert state.topic == "Test topic"
        assert state.max_iterations == 3
        assert state.iteration == 0
        assert state.status == "initialized"

    def test_state_has_new_leads(self):
        """Test has_new_leads property."""
        from deep_research.models.state import ResearchState

        state = ResearchState(
            topic="Test",
            max_iterations=3,
            new_leads=["lead1", "lead2"],
        )
        assert state.has_new_leads

        state.current_depth = 3
        assert not state.has_new_leads
