"""Query Planner Agent - decomposes topics into sub-questions."""

import json
from typing import Any

from ..models.schemas import Priority, SubQuestion
from ..providers.base import LLMClient, LLMMessage
from .base import BaseAgent


class QueryPlannerAgent(BaseAgent):
    """Agent that plans research by breaking down topics into sub-questions."""

    SYSTEM_PROMPT = """You are a research planning specialist. Your task is to decompose a research topic into specific, actionable sub-questions.

Guidelines:
1. Break the topic into 3-7 focused sub-questions
2. Each sub-question should be specific and researchable
3. Assign priority (high/medium/low) based on importance
4. Include relevant search keywords for each
5. Ensure sub-questions cover different aspects of the topic

Output format: Return a JSON array of sub-questions with this structure:
[
    {
        "id": "q1",
        "question": "Specific research question",
        "priority": "high|medium|low",
        "keywords": ["keyword1", "keyword2"]
    }
]

Be thorough but focused. High-priority questions should address core aspects of the topic."""

    def __init__(self, llm_client: LLMClient, logger=None):
        super().__init__(llm_client, logger)

    async def run(self, topic: str) -> list[SubQuestion]:
        """Generate sub-questions for a research topic.

        Args:
            topic: The research topic

        Returns:
            List of SubQuestion objects
        """
        self.log_start(topic=topic)

        if not self.llm:
            raise ValueError("LLM client required for query planning")

        messages = [
            LLMMessage(role="system", content=self.SYSTEM_PROMPT),
            LLMMessage(
                role="user",
                content=f"Generate sub-questions for research topic: {topic}",
            ),
        ]

        response = await self.llm.complete(
            messages=messages,
            temperature=0.7,
            max_tokens=2000,
        )

        # Parse JSON response
        content = response.content.strip()
        # Handle markdown code blocks
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        try:
            data = json.loads(content)
            sub_questions = []
            for item in data:
                sub_questions.append(
                    SubQuestion(
                        id=item.get("id", f"q{len(sub_questions) + 1}"),
                        question=item["question"],
                        priority=Priority(item.get("priority", "medium")),
                        keywords=item.get("keywords", []),
                    )
                )
            self.log_end(status="completed", sub_questions_count=len(sub_questions))
            return sub_questions
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            # Fallback: create a basic structure
            fallback_questions = [
                SubQuestion(
                    id="q1",
                    question=f"What is {topic}?",
                    priority=Priority.HIGH,
                    keywords=[topic],
                ),
                SubQuestion(
                    id="q2",
                    question=f"What are the latest developments in {topic}?",
                    priority=Priority.HIGH,
                    keywords=[topic, "latest", "2024", "2025"],
                ),
            ]
            self.log_end(status="completed", sub_questions_count=len(fallback_questions))
            return fallback_questions
