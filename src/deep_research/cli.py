"""Command-line interface for deep research."""

import sys
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.tree import Tree

from .config import get_settings
from .providers.bailian_client import BailianClient
from .providers.openai_client import OpenAIClient
from .providers.anthropic_client import AnthropicClient
from .workflow.deep_research import DeepResearchWorkflow

app = typer.Typer(
    name="deep-research",
    help="Deep research agent - AI-powered research automation",
    no_args_is_help=True,
)
console = Console()


def check_api_keys():
    """Check if required API keys are set."""
    settings = get_settings()
    if settings.llm_provider == "anthropic":
        if not settings.anthropic_api_key:
            console.print(
                "[red]Error: ANTHROPIC_API_KEY not set. Please set your Anthropic API key.[/red]"
            )
            return False
    elif settings.llm_provider == "bailian":
        if not settings.bailian_api_key:
            console.print(
                "[red]Error: BAILIAN_API_KEY not set. Please set your Bailian API key. "
                "Get it from: https://bailian.console.aliyun.com/[/red]"
            )
            return False
    else:
        if not settings.openai_api_key:
            console.print(
                "[red]Error: OPENAI_API_KEY not set. Please set your OpenAI API key.[/red]"
            )
            return False
    return True


@app.command()
def research(
    topic: Annotated[str, typer.Argument(help="Research topic")],
    depth: Annotated[int, typer.Option("--depth", "-d", help="Maximum research depth")] = 3,
    output: Annotated[str, typer.Option("--output", "-o", help="Output file")] = "report.md",
    provider: Annotated[
        str, typer.Option("--provider", "-p", help="LLM provider (openai/anthropic/bailian)")
    ] = "",
    model: Annotated[str, typer.Option("--model", "-m", help="Model name")] = "",
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Verbose output")] = False,
):
    """Run deep research on a topic."""
    if not check_api_keys():
        raise typer.Exit(1)

    settings = get_settings()

    # Override provider/model if specified
    if provider:
        settings.llm_provider = provider  # type: ignore
    if model:
        if settings.llm_provider == "anthropic":
            settings.anthropic_model = model
        elif settings.llm_provider == "bailian":
            settings.bailian_model = model
        else:
            settings.openai_model = model

    # Create LLM client
    try:
        if settings.llm_provider == "anthropic":
            llm_client = AnthropicClient(
                model=settings.anthropic_model,
                api_key=settings.anthropic_api_key,
            )
        elif settings.llm_provider == "bailian":
            llm_client = BailianClient(
                model=settings.bailian_model,
                api_key=settings.bailian_api_key,
                base_url=settings.bailian_base_url,
            )
        else:
            llm_client = OpenAIClient(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
            )
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)

    # Get model name for display
    if settings.llm_provider == "anthropic":
        model_name = settings.anthropic_model
    elif settings.llm_provider == "bailian":
        model_name = settings.bailian_model
    else:
        model_name = settings.openai_model

    # Show configuration
    console.print(
        Panel.fit(
            f"[bold]Deep Research[/bold]\n"
            f"Topic: {topic}\n"
            f"Depth: {depth}\n"
            f"Provider: {settings.llm_provider}\n"
            f"Model: {model_name}",
            title="Configuration",
        )
    )

    # Create logger and workflow
    from .utils.research_logger import ResearchLogger

    logger = ResearchLogger(console)

    workflow = DeepResearchWorkflow(
        llm_client=llm_client,
        max_depth=depth,
        max_results_per_search=settings.max_results_per_search,
        min_source_score=settings.min_source_score,
        logger=logger,
        output_dir=settings.output_dir,
    )

    console.print("\n[bold blue]Starting Research Process...[/bold blue]\n")

    # Run research with progress
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Initializing...", total=None)

        try:
            report = workflow.run_sync(topic, progress=progress, task_id=task)
        except Exception as e:
            console.print(f"[red]Research failed: {e}[/red]")
            raise typer.Exit(1)

    # Display execution summary
    console.print("\n[bold green]Research Execution Summary[/bold green]")
    logger.display_summary()

    # Display results
    console.print("\n[green]Research complete![/green]")
    console.print(f"Iterations: {report.iterations}")
    console.print(f"Findings: {len(report.findings)}")
    console.print(f"Sources: {len(report.sources)}")

    # Save report to specified output file (if different from default)
    output_path = Path(output)
    if output != "report.md":
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report.to_markdown())
        console.print(f"\n[green]Report also saved to: {output_path.absolute()}[/green]")

    if verbose:
        console.print("\n" + "=" * 60)
        console.print(Markdown(report.to_markdown()))


@app.command()
def config():
    """Show current configuration."""
    settings = get_settings()

    table = Table(title="Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("LLM Provider", settings.llm_provider)
    table.add_row("OpenAI Model", settings.openai_model)
    table.add_row("Anthropic Model", settings.anthropic_model)
    table.add_row("Bailian Model", settings.bailian_model)
    table.add_row("Max Depth", str(settings.max_depth))
    table.add_row("Max Results/Search", str(settings.max_results_per_search))
    table.add_row("Min Source Score", str(settings.min_source_score))
    table.add_row("Max Concurrent", str(settings.max_concurrent_fetches))
    table.add_row("Output Directory", settings.output_dir)

    # Mask API keys
    openai_key = settings.openai_api_key
    anthropic_key = settings.anthropic_api_key
    bailian_key = settings.bailian_api_key
    table.add_row(
        "OpenAI API Key",
        f"{openai_key[:8]}..." if openai_key else "Not set",
    )
    table.add_row(
        "Anthropic API Key",
        f"{anthropic_key[:8]}..." if anthropic_key else "Not set",
    )
    table.add_row(
        "Bailian API Key",
        f"{bailian_key[:8]}..." if bailian_key else "Not set",
    )

    console.print(table)


if __name__ == "__main__":
    app()
