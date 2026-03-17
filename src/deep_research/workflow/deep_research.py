"""Deep Research Workflow - Main orchestrator."""

import asyncio
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.progress import Progress

from ..agents import (
    ContentFetcherAgent,
    QueryPlannerAgent,
    ReportGeneratorAgent,
    SearchExecutorAgent,
    SourceValidatorAgent,
    SynthesisAgent,
)
from ..models.schemas import Priority, ResearchReport
from ..models.state import ResearchState
from ..providers.base import LLMClient
from ..providers.openai_client import OpenAIClient
from ..utils.file_logger import ResearchFileLogger
from ..utils.research_logger import ResearchLogger


console = Console()


class DeepResearchWorkflow:
    """Main workflow orchestrator for deep research."""

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        max_depth: int = 3,
        max_results_per_search: int = 5,
        min_source_score: int = 50,
        logger: ResearchLogger | None = None,
        output_dir: str | Path | None = None,
    ):
        self.llm = llm_client or OpenAIClient()
        self.max_depth = max_depth
        self.max_results_per_search = max_results_per_search
        self.min_source_score = min_source_score
        self.logger = logger or ResearchLogger(console)
        self.output_dir = output_dir
        self.file_logger: ResearchFileLogger | None = None

        # Initialize agents with logger
        self.query_planner = QueryPlannerAgent(self.llm, self.logger)
        self.search_executor = SearchExecutorAgent(max_results_per_search, self.logger)
        self.content_fetcher = ContentFetcherAgent(5, min_source_score, self.logger)
        self.validator = SourceValidatorAgent(min_source_score, self.logger)
        self.synthesis = SynthesisAgent(self.llm, self.logger)
        self.report_generator = ReportGeneratorAgent(self.llm, self.logger)

    async def run(
        self,
        topic: str,
        progress: Progress | None = None,
        task_id: Any | None = None,
    ) -> ResearchReport:
        """Run the deep research workflow.

        Args:
            topic: Research topic
            progress: Optional Rich progress bar
            task_id: Progress task ID

        Returns:
            ResearchReport with findings
        """
        state = ResearchState(
            topic=topic,
            max_iterations=self.max_depth,
        )

        # Initialize file logger if output directory is configured
        if self.output_dir:
            self.file_logger = ResearchFileLogger(self.output_dir, topic)

        def update_status(msg: str):
            if progress and task_id:
                progress.update(task_id, description=msg)
            else:
                console.print(f"[blue]{msg}[/blue]")

        # Phase 1: Query Planning
        update_status("Planning research queries...")
        state.status = "planning"
        sub_questions = await self.query_planner.run(topic)
        state.sub_questions = sub_questions
        update_status(f"Generated {len(sub_questions)} sub-questions")

        # Log sub-questions to file
        if self.file_logger:
            self.file_logger.log_sub_questions(sub_questions)

        # Display all sub-questions
        console.print("\n[bold cyan]Research Sub-Questions:[/bold cyan]")
        for i, sq in enumerate(sub_questions, 1):
            priority_color = {
                Priority.HIGH: "red",
                Priority.MEDIUM: "yellow",
                Priority.LOW: "dim",
            }.get(sq.priority, "white")
            console.print(
                f"  {i}. [{priority_color}]{sq.priority.upper()}[/{priority_color}] {sq.question}"
            )
        console.print()

        # Recursive research loop
        all_findings: list[Any] = []
        all_scores: dict[str, Any] = {}

        while state.iteration < self.max_depth:
            state.iteration += 1
            state.current_depth = state.iteration
            update_status(f"Research iteration {state.iteration}/{self.max_depth}...")

            # Phase 2: Search
            state.status = "searching"
            # Filter unanswered high-priority questions
            active_questions = [
                sq
                for sq in state.sub_questions
                if not sq.answered and sq.priority in (Priority.HIGH, Priority.MEDIUM)
            ][:3]  # Limit to top 3 per iteration

            if not active_questions and not state.new_leads:
                update_status("No more questions to research")
                break

            search_results = await self.search_executor.run(
                active_questions,
                additional_queries=state.new_leads[:3] if state.iteration > 1 else None,
            )
            state.search_results.extend(search_results)
            update_status(f"Found {len(search_results)} search results")

            # Log search results to file
            if self.file_logger:
                for sq in active_questions:
                    sq_results = [
                        r for r in search_results
                        if sq.question.lower() in r.title.lower() or sq.question.lower() in r.snippet.lower()
                    ]
                    if sq_results:
                        self.file_logger.log_search_results(sq.question, sq_results)

            # Phase 3: Content Fetching
            state.status = "fetching"
            contents = await self.content_fetcher.run(search_results)
            state.fetched_content.extend(contents)
            update_status(f"Fetched {len(contents)} content items")

            # Log fetched content to file
            if self.file_logger:
                for content in contents:
                    self.file_logger.log_fetched_content(content)

            # Phase 4: Source Validation
            state.status = "validating"
            scores = await self.validator.run(contents, search_results)
            state.source_scores.update(scores)
            all_scores.update(scores)

            # Filter high-quality sources
            valid_urls = self.validator.filter_by_score(scores, self.min_source_score)
            update_status(f"Validated {len(valid_urls)} credible sources")

            # Phase 5: Synthesis
            state.status = "analyzing"
            valid_contents = [c for c in contents if str(c.url) in valid_urls]
            findings, new_leads, summary = await self.synthesis.run(
                valid_contents,
                scores,
                active_questions,
                iteration=state.iteration,
            )
            state.findings.extend(findings)
            state.new_leads = new_leads
            all_findings.extend(findings)

            # Log findings to file
            if self.file_logger:
                self.file_logger.log_findings(findings)

            # Mark questions as answered
            for sq in active_questions:
                sq.answered = True

            update_status(f"Synthesized {len(findings)} findings, {len(new_leads)} new leads")

            # Check if we should continue
            if not state.has_new_leads:
                update_status("No new leads, finalizing...")
                break

        # Phase 6: Report Generation
        update_status("Generating final report...")
        state.status = "complete"
        state.completed_at = __import__("datetime").datetime.utcnow()

        report = await self.report_generator.run(state, all_scores)

        # Log final report to file
        if self.file_logger:
            self.file_logger.log_report(report)
            output_path = self.file_logger.finalize(iterations=state.iteration)
            console.print(f"[dim]Research data saved to: {output_path}[/dim]")

        return report

    def run_sync(
        self,
        topic: str,
        progress: Progress | None = None,
        task_id: Any | None = None,
    ) -> ResearchReport:
        """Synchronous wrapper for run()."""
        return asyncio.run(self.run(topic, progress, task_id))
