"""Synthesis Agent - integrates information from multiple sources."""

import json
import uuid
from typing import Any

from ..models.schemas import ContentItem, Priority, ResearchFinding, SourceScore, SubQuestion
from ..providers.base import LLMClient, LLMMessage
from .base import BaseAgent


class SynthesisAgent(BaseAgent):
    """Agent that synthesizes information from multiple sources."""

    SYSTEM_PROMPT = """You are a research synthesis specialist.
Your task is to analyze content from multiple sources and extract key findings.

Guidelines:
1. Identify factual claims and key insights from each source
2. Cross-reference information across sources
3. Note agreements, contradictions, and gaps
4. Assess confidence levels for each finding
5. Identify new research leads (follow-up questions)

Output format: Return a JSON object with:
{
    "findings": [
        {
            "content": "The key finding/summary",
            "sources": ["url1", "url2"],
            "confidence": 0.8,
            "related_questions": ["follow-up question 1", "follow-up question 2"]
        }
    ],
    "new_leads": ["New questions that need research"],
    "summary": "Overall synthesis paragraph"
}

Be objective and cite sources. Confidence should reflect source quality and consistency."""

    def __init__(self, llm_client: LLMClient, logger=None):
        super().__init__(llm_client, logger)

    async def run(
        self,
        contents: list[ContentItem],
        scores: dict[str, SourceScore],
        sub_questions: list[SubQuestion],
        iteration: int = 1,
    ) -> tuple[list[ResearchFinding], list[str], str]:
        """Synthesize information from sources.

        Args:
            contents: Fetched content items
            scores: Source credibility scores
            sub_questions: Original research questions
            iteration: Current research iteration

        Returns:
            Tuple of (findings, new_leads, summary)
        """
        self.log_start(
            iteration=iteration,
            contents_count=len(contents),
            sub_questions=[sq.question for sq in sub_questions],
        )

        if not self.llm:
            # Simple synthesis without LLM
            findings, new_leads, summary = self._simple_synthesis(contents, scores, sub_questions)
            self._log_findings(findings)
            self.log_end(
                status="completed",
                findings_count=len(findings),
                new_leads_count=len(new_leads),
            )
            return findings, new_leads, summary

        # Build context for LLM
        context_parts = []
        context_parts.append(f"Research Iteration: {iteration}")
        context_parts.append(f"Original Questions: {[sq.question for sq in sub_questions]}")
        context_parts.append("\n--- Sources ---")

        # Sort by score and take top sources
        sorted_contents = sorted(
            contents,
            key=lambda c: (
                scores.get(str(c.url), SourceScore(url=c.url, score=50, reasoning="")).score
            ),
            reverse=True,
        )[:10]  # Limit to top 10

        for content in sorted_contents:
            score = scores.get(str(content.url))
            score_info = f"[Score: {score.score}]" if score else "[No score]"
            context_parts.append(f"\nSource: {content.url} {score_info}")
            context_parts.append(f"Title: {content.title}")
            # Truncate content for context window
            content_preview = (
                content.content[:2000] + "..." if len(content.content) > 2000 else content.content
            )
            context_parts.append(f"Content:\n{content_preview}")

        messages = [
            LLMMessage(role="system", content=self.SYSTEM_PROMPT),
            LLMMessage(
                role="user",
                content=f"Synthesize the following research sources:\n\n{''.join(context_parts)}",
            ),
        ]

        response = await self.llm.complete(
            messages=messages,
            temperature=0.7,
            max_tokens=4000,
        )

        # Parse JSON response
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        try:
            data = json.loads(content)

            findings = []
            for f in data.get("findings", []):
                findings.append(
                    ResearchFinding(
                        id=str(uuid.uuid4()),
                        content=f["content"],
                        sources=f.get("sources", []),
                        confidence=f.get("confidence", 0.5),
                        related_questions=f.get("related_questions", []),
                    )
                )

            new_leads = data.get("new_leads", [])
            summary = data.get("summary", "")

            # Log findings with sources
            self._log_findings(findings)

            self.log_end(
                status="completed",
                findings_count=len(findings),
                new_leads_count=len(new_leads),
            )

            return findings, new_leads, summary

        except (json.JSONDecodeError, KeyError) as e:
            # Fallback to simple synthesis
            findings, new_leads, summary = self._simple_synthesis(contents, scores, sub_questions)
            self._log_findings(findings)
            self.log_end(
                status="completed",
                findings_count=len(findings),
                new_leads_count=len(new_leads),
            )
            return findings, new_leads, summary

    def _log_findings(self, findings: list[ResearchFinding]) -> None:
        """Log findings with their sources."""
        if self.logger:
            for finding in findings:
                sources_str = [str(s) for s in finding.sources]
                self.logger.log_finding(finding.content, sources_str)

    def _simple_synthesis(
        self,
        contents: list[ContentItem],
        scores: dict[str, SourceScore],
        sub_questions: list[SubQuestion],
    ) -> tuple[list[ResearchFinding], list[str], str]:
        """Simple synthesis without LLM."""
        findings: list[ResearchFinding] = []
        new_leads: list[str] = []

        # Create basic findings from each content
        for content in contents:
            score = scores.get(str(content.url))
            if score and score.score >= 50:
                # Extract key sentences (simple heuristic: first sentence of paragraphs)
                paragraphs = [p.strip() for p in content.content.split("\n\n") if p.strip()]
                for para in paragraphs[:3]:  # Top 3 paragraphs
                    first_sentence = para.split(".")[0] + "." if "." in para else para[:200]
                    if len(first_sentence) > 50:
                        findings.append(
                            ResearchFinding(
                                id=str(uuid.uuid4()),
                                content=first_sentence,
                                sources=[str(content.url)],
                                confidence=score.score / 100,
                            )
                        )

        # Generate new leads from unanswered questions
        for sq in sub_questions:
            if not sq.answered and sq.priority == Priority.HIGH:
                new_leads.append(f"Need more research on: {sq.question}")

        summary = f"Found {len(findings)} key points from {len(contents)} sources."

        return findings, new_leads, summary
