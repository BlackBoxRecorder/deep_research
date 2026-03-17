"""File-based research logger for saving research artifacts to disk."""

import json
import re
from datetime import datetime
from pathlib import Path

from ..models.schemas import ContentItem, ResearchFinding, ResearchReport, SearchResult, SubQuestion


class ResearchFileLogger:
    """Logger that saves research artifacts to files in a structured directory."""

    def __init__(self, output_dir: str | Path, topic: str):
        """Initialize file logger with output directory and research topic.

        Args:
            output_dir: Base output directory path
            topic: Research topic (used to create subdirectory)
        """
        self.base_dir = Path(output_dir)
        # Create safe directory name from topic
        self.topic_slug = self._slugify(topic)
        self.research_dir = self.base_dir / self.topic_slug
        self.topic = topic

        # Create directory structure
        self._create_directories()

        # Initialize metadata
        self.metadata = {
            "topic": topic,
            "started_at": datetime.utcnow().isoformat(),
            "sub_questions": [],
            "search_queries": [],
            "fetched_urls": [],
            "findings": [],
        }

    def _slugify(self, text: str) -> str:
        """Convert text to safe directory name."""
        # Remove special characters, keep alphanumeric and spaces
        slug = re.sub(r"[^\w\s-]", "", text)
        # Replace spaces with underscores
        slug = re.sub(r"[-\s]+", "_", slug)
        # Limit length
        return slug[:50].lower().strip("_")

    def _create_directories(self) -> None:
        """Create the directory structure for research output."""
        # Create subdirectories
        (self.research_dir / "content").mkdir(parents=True, exist_ok=True)
        (self.research_dir / "metadata").mkdir(parents=True, exist_ok=True)

    def log_sub_questions(self, sub_questions: list[SubQuestion]) -> None:
        """Save sub-questions to file.

        Args:
            sub_questions: List of generated sub-questions
        """
        data = []
        for sq in sub_questions:
            data.append({
                "id": sq.id,
                "question": sq.question,
                "priority": sq.priority,
                "keywords": sq.keywords,
                "answered": sq.answered,
            })

        self.metadata["sub_questions"] = data

        filepath = self.research_dir / "metadata" / "sub_questions.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def log_search_results(self, query: str, results: list[SearchResult]) -> None:
        """Save search results to file.

        Args:
            query: Search query string
            results: List of search results
        """
        # Create safe filename from query
        query_slug = self._slugify(query)[:30]
        timestamp = datetime.utcnow().strftime("%H%M%S")
        filename = f"search_{query_slug}_{timestamp}.json"

        data = {
            "query": query,
            "timestamp": datetime.utcnow().isoformat(),
            "results": [
                {
                    "title": r.title,
                    "url": str(r.url),
                    "snippet": r.snippet,
                    "source": r.source,
                }
                for r in results
            ],
        }

        self.metadata["search_queries"].append({
            "query": query,
            "result_count": len(results),
            "file": filename,
        })

        filepath = self.research_dir / "metadata" / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def log_fetched_content(self, content: ContentItem) -> None:
        """Save fetched webpage content to file.

        Args:
            content: Fetched content item
        """
        # Create safe filename from URL
        url_slug = self._slugify(content.title)[:30] or "untitled"
        timestamp = datetime.utcnow().strftime("%H%M%S")
        filename = f"{url_slug}_{timestamp}.md"

        # Save content as markdown
        filepath = self.research_dir / "content" / filename
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"# {content.title}\n\n")
            f.write(f"**URL:** {content.url}\n\n")
            f.write(f"**Fetched at:** {content.fetched_at.isoformat()}\n\n")
            if content.metadata:
                f.write("**Metadata:**\n")
                for key, value in content.metadata.items():
                    f.write(f"- {key}: {value}\n")
                f.write("\n")
            f.write("---\n\n")
            f.write(content.content)

        self.metadata["fetched_urls"].append({
            "title": content.title,
            "url": str(content.url),
            "file": filename,
        })

    def log_findings(self, findings: list[ResearchFinding]) -> None:
        """Save research findings to file.

        Args:
            findings: List of research findings
        """
        data = []
        for finding in findings:
            data.append({
                "id": finding.id,
                "content": finding.content,
                "sources": [str(s) for s in finding.sources],
                "confidence": finding.confidence,
                "related_questions": finding.related_questions,
                "discovered_at": finding.discovered_at.isoformat(),
            })

        self.metadata["findings"].extend(data)

        filepath = self.research_dir / "metadata" / "findings.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def log_report(self, report: ResearchReport) -> None:
        """Save final research report to file.

        Args:
            report: Final research report
        """
        # Save as markdown
        report_path = self.research_dir / "report.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report.to_markdown())

        # Save as JSON for structured data
        json_path = self.research_dir / "metadata" / "report.json"
        report_data = {
            "topic": report.topic,
            "summary": report.summary,
            "sections": report.sections,
            "findings": [
                {
                    "id": f.id,
                    "content": f.content,
                    "sources": [str(s) for s in f.sources],
                    "confidence": f.confidence,
                }
                for f in report.findings
            ],
            "sources": report.sources,
            "iterations": report.iterations,
            "generated_at": report.generated_at.isoformat(),
        }
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)

    def finalize(self, iterations: int = 0) -> Path:
        """Finalize logging and save metadata.

        Args:
            iterations: Number of research iterations

        Returns:
            Path to the research directory
        """
        self.metadata["completed_at"] = datetime.utcnow().isoformat()
        self.metadata["iterations"] = iterations

        # Save main metadata file
        metadata_path = self.research_dir / "metadata.json"
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)

        return self.research_dir

    def get_output_path(self) -> Path:
        """Get the path to the research output directory."""
        return self.research_dir
