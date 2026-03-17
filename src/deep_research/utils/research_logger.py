"""Research process logger for tracking agent execution."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from rich.console import Console
from rich.tree import Tree


@dataclass
class AgentExecution:
    """Record of a single agent execution."""

    agent_name: str
    start_time: datetime
    end_time: datetime | None = None
    inputs: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, Any] = field(default_factory=dict)
    status: str = "running"  # running, completed, failed

    @property
    def duration_ms(self) -> float:
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() * 1000
        return 0.0


@dataclass
class SearchRecord:
    """Record of a search operation."""

    query: str
    results: list[dict[str, str]] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.utcnow)


class ResearchLogger:
    """Logger for tracking research execution process."""

    def __init__(self, console: Console | None = None):
        self.console = console or Console()
        self.agent_executions: list[AgentExecution] = []
        self.searches: list[SearchRecord] = []
        self.current_execution: AgentExecution | None = None

    def start_agent(self, agent_name: str, **inputs: Any) -> AgentExecution:
        """Start logging an agent execution."""
        execution = AgentExecution(
            agent_name=agent_name,
            start_time=datetime.utcnow(),
            inputs=inputs,
        )
        self.current_execution = execution
        self.agent_executions.append(execution)

        # Real-time display of agent start
        self.console.print(f"[dim]▶ {agent_name}...[/dim]")
        return execution

    def end_agent(self, status: str = "completed", **outputs: Any) -> None:
        """End the current agent execution."""
        if self.current_execution:
            self.current_execution.end_time = datetime.utcnow()
            self.current_execution.status = status
            self.current_execution.outputs = outputs

            duration = self.current_execution.duration_ms
            status_icon = "✓" if status == "completed" else "✗"
            self.console.print(
                f"[dim]{status_icon} {self.current_execution.agent_name} ({duration:.0f}ms)[/dim]"
            )
            self.current_execution = None

    def log_search(self, query: str, results: list[dict[str, str]]) -> None:
        """Log a search operation with results."""
        record = SearchRecord(query=query, results=results)
        self.searches.append(record)

        # Real-time display of search results
        self.console.print(f"[cyan]  🔍 Search: {query}[/cyan]")
        for i, result in enumerate(results, 1):
            title = result.get("title", "Untitled")
            url = result.get("url", "")
            self.console.print(f"[dim]     {i}. {title}[/dim]")
            self.console.print(f"[dim]        {url}[/dim]")

    def log_fetch(self, title: str, url: str, content_length: int) -> None:
        """Log a content fetch operation."""
        self.console.print(f"[dim]  📄 Fetched: {title} ({content_length} chars)[/dim]")

    def log_finding(self, content: str, sources: list[str]) -> None:
        """Log a research finding with sources."""
        preview = content[:80] + "..." if len(content) > 80 else content
        sources_str = ", ".join(sources[:2]) if sources else "None"
        self.console.print(f"[dim]  💡 Finding: {preview}[/dim]")
        self.console.print(f"[dim]     Sources: {sources_str}[/dim]")

    def display_summary(self) -> None:
        """Display a summary of all executions."""
        tree = Tree("[bold]Research Execution Summary[/bold]")

        for execution in self.agent_executions:
            status_color = "green" if execution.status == "completed" else "red"
            node = tree.add(
                f"[{status_color}]{execution.agent_name}[/{status_color}] "
                f"({execution.duration_ms:.0f}ms)"
            )

            # Show input summary
            if execution.inputs:
                inputs_node = node.add("[dim]Inputs:[/dim]")
                for key, value in execution.inputs.items():
                    inputs_node.add(f"[dim]{key}: {self._truncate(str(value), 50)}[/dim]")

            # Show output summary
            if execution.outputs:
                outputs_node = node.add("[dim]Outputs:[/dim]")
                for key, value in execution.outputs.items():
                    outputs_node.add(f"[dim]{key}: {self._truncate(str(value), 50)}[/dim]")

        self.console.print(tree)

    def _truncate(self, text: str, length: int) -> str:
        """Truncate text to specified length."""
        if len(text) > length:
            return text[:length] + "..."
        return text
