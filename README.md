# AgentBench

<div align="center">

**Benchmark your AI coding assistants with real-world tasks**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://docs.astral.sh/ruff/)

</div>

---

## Why AgentBench?

There's no standardized way to evaluate AI coding assistants. Each tool claims to be the best, but how do you actually compare them?

**AgentBench** solves this by providing:

- **Real-world tasks** — Not toy problems. Actual coding challenges developers face daily.
- **Fair comparison** — Same tasks, same conditions, measurable metrics.
- **Multiple dimensions** — Correctness, code quality, response time, token efficiency.
- **Extensible** — Add your own benchmarks, adapters, and metrics.

## Supported Agents

| Agent | Status | Notes |
|-------|--------|-------|
| Claude Code | ✅ Supported | Via CLI integration |
| MiMo | ✅ Supported | OpenAI-compatible API |
| DeepSeek | ✅ Supported | OpenAI-compatible API |
| GPT-4 | ✅ Supported | OpenAI API |
| Cursor | 🔜 Planned | VS Code extension |
| Copilot | 🔜 Planned | GitHub integration |

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/your-username/agent-bench.git
cd agent-bench

# Install in development mode
pip install -e ".[dev]"
```

### Run Your First Benchmark

```bash
# List available benchmarks
agent-bench list

# Run a benchmark against Claude Code
agent-bench run --adapter claude --tasks code_generation

# Run with limited tasks
agent-bench run --adapter mimo --tasks bug_fix --max-tasks 5

# Compare multiple agents
agent-bench compare --adapters claude,mimo,deepseek --tasks code_generation

# Generate a report
agent-bench report --input results/comparison_code_generation.json --format html
```

## Benchmark Categories

| Category | Tasks | Description |
|----------|-------|-------------|
| `code_generation` | 10 | Generate working code from descriptions |
| `bug_fix` | 10 | Identify and fix bugs in existing code |
| `refactoring` | 10 | Improve code quality while maintaining functionality |
| `architecture` | 10 | Design system architectures |

## Example Results

```
============================================================================
COMPARISON RESULTS
============================================================================

Adapter         Tasks    Success    Overall    Correct    Quality    Latency
----------------------------------------------------------------------
claude-code     10       10         82.5       88.0       75.3       2340ms
mimo            10       9          78.2       85.5       70.1       1850ms
deepseek        10       10         76.8       82.0       71.8       2100ms
```

### Detailed Score Breakdown

```
Adapter: claude-code
============================================================
Tasks: 10 | Success: 10 | Failed: 0
Avg Latency: 2340ms | Avg Tokens: 1250

Scores (avg):
  Correctness:  88.0/100
  Code Quality: 75.3/100
  Completeness: 84.2/100
  Overall:      82.5/100
```

## Custom Benchmarks

Create your own benchmark by adding a JSON file to `benchmarks/`:

```json
{
  "title": "My Custom Benchmark",
  "description": "Test specific skills",
  "version": "1.0",
  "tasks": [
    {
      "id": "custom_01",
      "name": "My Task",
      "category": "code_generation",
      "difficulty": "medium",
      "prompt": "Write a function that...",
      "requirements": ["function", "return", "error handling"],
      "expected_patterns": ["def ", "return", "try:"]
    }
  ]
}
```

### Task Fields

| Field | Required | Description |
|-------|----------|-------------|
| `id` | Yes | Unique task identifier |
| `name` | Yes | Human-readable task name |
| `category` | Yes | Task category (code_generation, bug_fix, refactoring, architecture) |
| `difficulty` | Yes | easy, medium, or hard |
| `prompt` | Yes | The task description sent to the agent |
| `requirements` | No | Keywords that should appear in the solution |
| `expected_patterns` | No | Regex patterns for validation |

## Metrics

AgentBench evaluates responses across three dimensions:

1. **Correctness (50%)** — Does the solution work? Are the requirements met?
2. **Code Quality (20%)** — Is the code well-structured? Does it follow best practices?
3. **Completeness (30%)** — Are all requirements addressed? Is the solution comprehensive?

### Quality Indicators

- Docstrings and comments
- Type hints
- Error handling
- Logging usage
- Clean code patterns

## Project Structure

```
agent-bench/
├── src/
│   └── agent_bench/
│       ├── __init__.py
│       ├── cli.py              # Click CLI interface
│       ├── runner.py           # Benchmark execution engine
│       ├── metrics.py          # Scoring and metrics
│       ├── report.py           # Report generation (MD, HTML, JSON)
│       └── adapters/
│           ├── __init__.py
│           ├── base.py         # Abstract adapter interface
│           ├── claude_code.py  # Claude Code CLI adapter
│           └── openai_compatible.py  # OpenAI-compatible API adapter
├── benchmarks/                 # Benchmark task definitions
│   ├── code_generation.json
│   ├── bug_fix.json
│   ├── refactoring.json
│   └── architecture.json
├── results/                    # Generated reports and results
├── pyproject.toml
├── LICENSE
└── README.md
```

## Adding a New Adapter

Create a new adapter by extending `BaseAdapter`:

```python
from agent_bench.adapters.base import BaseAdapter, AgentResponse

class MyAdapter(BaseAdapter):
    def __init__(self, **kwargs):
        super().__init__(name="my-agent", **kwargs)

    def execute(self, prompt: str, **kwargs) -> AgentResponse:
        # Call your agent API here
        response = call_my_agent(prompt)

        return AgentResponse(
            content=response.text,
            model="my-model",
            tokens_used=response.tokens,
            latency_ms=response.latency,
        )

    def is_available(self) -> bool:
        # Check if your agent is configured
        return bool(self.api_key)
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run linter
ruff check src/

# Format code
ruff format src/
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Built with ❤️ for the AI coding community**

</div>
