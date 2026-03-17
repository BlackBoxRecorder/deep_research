# Deep Research Agent

A command-line deep research tool powered by AI, inspired by OpenAI's Deep Research feature.

## Features

- **Multi-Agent Architecture**: Modular agents for query planning, search, validation, synthesis, and report generation
- **Recursive Research**: Automatically explores new leads up to configurable depth
- **Source Validation**: Credibility scoring based on domain reputation and content quality
- **Multi-Provider LLM Support**: OpenAI, Anthropic Claude, and Alibaba Cloud Bailian (百炼)
- **Rich CLI**: Progress bars, tables, and formatted output

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd deep_research

# Install with uv
uv sync

# Or install with pip
pip install -e .
```

## Configuration

Copy `.env.example` to `.env` and configure your API keys:

```bash
cp .env.example .env
```

Edit `.env` with your API keys:
```env
# Choose provider
LLM_PROVIDER=openai

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# Or Anthropic
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-3-5-haiku-20241022

# Or Alibaba Cloud Bailian (百炼)
BAILIAN_API_KEY=sk-...
BAILIAN_MODEL=qwen-max
```

## Usage

### Basic Research

```bash
# Run research on a topic
deep-research research "AI agents in 2025"

# Specify depth
deep-research research "Quantum computing" --depth 5

# Save to specific file
deep-research research "Climate change" -o climate_report.md
```

### Options

```bash
deep-research research --help
```

- `TOPIC`: The research topic (required)
- `--depth, -d`: Maximum research depth (default: 3)
- `--output, -o`: Output file path (default: report.md)
- `--provider, -p`: LLM provider override (openai/anthropic/bailian)
- `--model, -m`: Model name override
- `--verbose, -v`: Show full report in terminal

### Configuration Check

```bash
deep-research config
```

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│              DeepResearchOrchestrator (Workflow)                 │
└─────────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌──────────────┐   ┌──────────────────┐   ┌──────────────────┐
│ QueryPlanner │   │ ResearchExecutor │   │ ReportGenerator  │
└──────────────┘   └──────────────────┘   └──────────────────┘
                          │
    ┌─────────────────────┼─────────────────────┐
    ▼                     ▼                     ▼
┌──────────┐      ┌──────────────┐      ┌──────────────┐
│  Search  │      │ContentFetcher│      │SourceValidate│
└──────────┘      └──────────────┘      └──────────────┘
```

## Agents

| Agent | Responsibility |
|-------|---------------|
| QueryPlanner | Decomposes topics into sub-questions |
| SearchExecutor | Performs DuckDuckGo searches |
| ContentFetcher | Fetches and parses web content |
| SourceValidator | Scores source credibility (0-100) |
| SynthesisAgent | Integrates multi-source information |
| ReportGenerator | Creates structured Markdown reports |

## Development

```bash
# Run tests
pytest

# Format code
ruff format .

# Lint
ruff check .
```

## License

MIT
