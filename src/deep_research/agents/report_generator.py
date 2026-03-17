"""Report Generator Agent - creates the final research report."""

import json
import uuid
from typing import Any

from ..models.schemas import ResearchFinding, ResearchReport, SourceScore
from ..models.state import ResearchState
from ..providers.base import LLMClient, LLMMessage
from .base import BaseAgent


class ReportGeneratorAgent(BaseAgent):
    """Agent that generates the final research report."""

    SYSTEM_PROMPT = """You are a professional research report writer. Create a comprehensive, well-structured markdown report.

Report structure:
1. Executive Summary - Concise overview of key findings
2. Key Findings - Detailed findings with supporting evidence
3. Analysis - Synthesis and interpretation
4. Sources - List of references

Guidelines:
- Use clear, professional language
- Cite sources for all factual claims
- Organize findings logically
- Include specific details and data where available
- Note confidence levels and uncertainties
- Add a Mermaid flow diagram showing the research process

Output format: Return a JSON object:
{
    "summary": "Executive summary paragraph",
    "sections": [
        {
            "title": "Section title",
            "content": "Section content in markdown"
        }
    ],
    "mermaid_diagram": "flowchart TD diagram code"
}
"""

    def __init__(self, llm_client: LLMClient, logger=None):
        super().__init__(llm_client, logger)

    async def run(
        self,
        state: ResearchState,
        scores: dict[str, SourceScore],
    ) -> ResearchReport:
        """Generate the final research report.

        Args:
            state: Research state with all findings
            scores: Source credibility scores

        Returns:
            ResearchReport object
        """
        self.log_start(
            topic=state.topic,
            iterations=state.iteration,
            findings_count=len(state.findings),
            sources_count=len(state.fetched_content),
        )

        if not self.llm:
            report = self._generate_simple_report(state, scores)
            self.log_end(status="completed")
            return report

        # Build context
        context_parts = []
        context_parts.append(f"Topic: {state.topic}")
        context_parts.append(f"Research Duration: {state.duration_seconds:.1f}s")
        context_parts.append(f"Iterations: {state.iteration}")
        context_parts.append(f"Sources Found: {len(state.fetched_content)}")
        context_parts.append(f"Total Findings: {len(state.findings)}")

        context_parts.append("\n--- Key Findings ---")
        for finding in state.findings[:20]:  # Limit findings
            context_parts.append(f"\nFinding: {finding.content[:500]}")
            context_parts.append(f"Confidence: {finding.confidence}")
            context_parts.append(f"Sources: {finding.sources}")

        context_parts.append("\n--- Source Credibility ---")
        for url, score in sorted(scores.items(), key=lambda x: x[1].score, reverse=True)[:15]:
            context_parts.append(f"- {url}: {score.score}/100")

        messages = [
            LLMMessage(role="system", content=self.SYSTEM_PROMPT),
            LLMMessage(
                role="user",
                content=f"Generate a research report based on:\n\n{''.join(context_parts)}",
            ),
        ]

        response = await self.llm.complete(
            messages=messages,
            temperature=0.7,
            max_tokens=6000,
        )

        # Parse JSON response
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        try:
            data = json.loads(content)

            # Build sources list
            sources = [
                {"url": url, "score": score.score, "reasoning": score.reasoning}
                for url, score in scores.items()
            ]
            sources.sort(key=lambda x: x["score"], reverse=True)

            report = ResearchReport(
                topic=state.topic,
                summary=data.get("summary", ""),
                sections=data.get("sections", []),
                findings=state.findings,
                sources=sources,
                mermaid_diagram=data.get("mermaid_diagram", self._generate_mermaid(state)),
                iterations=state.iteration,
            )
            self.log_end(status="completed")
            return report

        except (json.JSONDecodeError, KeyError) as e:
            report = self._generate_simple_report(state, scores)
            self.log_end(status="completed")
            return report

    def _generate_simple_report(
        self,
        state: ResearchState,
        scores: dict[str, SourceScore],
    ) -> ResearchReport:
        """Generate a simple report without LLM."""
        # Build sections
        sections = []

        # Group findings by confidence
        high_conf = [f for f in state.findings if f.confidence >= 0.7]
        med_conf = [f for f in state.findings if 0.4 <= f.confidence < 0.7]
        low_conf = [f for f in state.findings if f.confidence < 0.4]

        if high_conf:
            sections.append(
                {
                    "title": "High Confidence Findings",
                    "content": "\n\n".join([f"- {f.content}" for f in high_conf[:10]]),
                }
            )

        if med_conf:
            sections.append(
                {
                    "title": "Medium Confidence Findings",
                    "content": "\n\n".join([f"- {f.content}" for f in med_conf[:10]]),
                }
            )

        # Build sources list
        sources = [
            {"url": url, "score": score.score, "reasoning": score.reasoning}
            for url, score in scores.items()
        ]
        sources.sort(key=lambda x: x["score"], reverse=True)

        summary = f"""Research on '{state.topic}' completed in {state.duration_seconds:.1f} seconds.
Found {len(state.findings)} findings from {len(state.fetched_content)} sources across {state.iteration} iteration(s).
{len(high_conf)} high-confidence findings, {len(med_conf)} medium-confidence, {len(low_conf)} low-confidence."""

        return ResearchReport(
            topic=state.topic,
            summary=summary,
            sections=sections,
            findings=state.findings,
            sources=sources,
            mermaid_diagram=self._generate_mermaid(state),
            iterations=state.iteration,
        )

    def _generate_mermaid(self, state: ResearchState) -> str:
        """Generate a Mermaid diagram of the research process."""
        diagram = ["flowchart TD"]
        diagram.append("    A[User Topic] --> B[Query Planner]")
        diagram.append("    B --> C[Search Executor]")
        diagram.append("    C --> D[Content Fetcher]")
        diagram.append("    D --> E[Source Validator]")
        diagram.append("    E --> F[Synthesis Agent]")

        if state.iteration > 1:
            diagram.append("    F -->|More Research Needed| C")
            diagram.append(f"    F -->|After {state.iteration} iterations| G[Report Generator]")
        else:
            diagram.append("    F --> G[Report Generator]")

        diagram.append("    G --> H[Final Report]")

        # Add stats
        diagram.append(f"    style A fill:#f9f,stroke:#333,stroke-width:2px")
        diagram.append(f"    style H fill:#9f9,stroke:#333,stroke-width:2px")

        return "\n".join(diagram)
