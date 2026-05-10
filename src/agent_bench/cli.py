"""CLI interface for AgentBench."""

import sys
from pathlib import Path

import click

from .adapters.claude_code import ClaudeCodeAdapter
from .adapters.openai_compatible import OpenAICompatibleAdapter
from .report import ReportGenerator
from .runner import BenchmarkRunner


def get_adapter(name: str, **kwargs):
    """Get an adapter by name."""
    adapters = {
        "claude": lambda: ClaudeCodeAdapter(**kwargs),
        "claude-code": lambda: ClaudeCodeAdapter(**kwargs),
        "mimo": lambda: OpenAICompatibleAdapter(provider="mimo", **kwargs),
        "deepseek": lambda: OpenAICompatibleAdapter(provider="deepseek", **kwargs),
        "openai": lambda: OpenAICompatibleAdapter(provider="openai", **kwargs),
    }

    if name not in adapters:
        click.echo(f"Error: Unknown adapter '{name}'", err=True)
        click.echo(f"Available adapters: {', '.join(adapters.keys())}", err=True)
        sys.exit(1)

    return adapters[name]()


@click.group()
@click.version_option(version="0.1.0", prog_name="agent-bench")
def cli():
    """AgentBench - Benchmark your AI coding assistants with real-world tasks."""
    pass


@cli.command()
@click.option("--adapter", "-a", required=True, help="Adapter to use (claude, mimo, deepseek, openai)")
@click.option("--tasks", "-t", required=True, help="Benchmark name to run")
@click.option("--max-tasks", "-n", type=int, help="Maximum number of tasks to run")
@click.option("--output", "-o", help="Output filename (without extension)")
def run(adapter: str, tasks: str, max_tasks: int, output: str):
    """Run a benchmark against an AI agent."""
    runner = BenchmarkRunner()

    # Check if benchmark exists
    try:
        runner.load_benchmark(tasks)
    except FileNotFoundError as e:
        click.echo(f"Error: {e}", err=True)
        click.echo("\nAvailable benchmarks:")
        for b in runner.list_benchmarks():
            click.echo(f"  - {b['name']}: {b['title']} ({b['task_count']} tasks)")
        sys.exit(1)

    # Get adapter
    agent = get_adapter(adapter)

    if not agent.is_available():
        click.echo(f"Error: {adapter} adapter is not available. Check your configuration.", err=True)
        sys.exit(1)

    # Run benchmark
    results = runner.run_benchmark(agent, tasks, max_tasks)

    # Save results
    if not output:
        output = f"{adapter}_{tasks}"

    runner.save_results(results, output)


@cli.command()
@click.option("--adapters", "-a", required=True, help="Comma-separated list of adapters to compare")
@click.option("--tasks", "-t", required=True, help="Benchmark name to run")
@click.option("--max-tasks", "-n", type=int, help="Maximum number of tasks per adapter")
@click.option("--output", "-o", help="Output filename (without extension)")
def compare(adapters: str, tasks: str, max_tasks: int, output: str):
    """Compare multiple AI agents on the same benchmark."""
    runner = BenchmarkRunner()

    # Parse adapters
    adapter_names = [a.strip() for a in adapters.split(",")]
    agents = []

    for name in adapter_names:
        try:
            agent = get_adapter(name)
            if agent.is_available():
                agents.append(agent)
            else:
                click.echo(f"Warning: {name} is not available, skipping...", err=True)
        except Exception as e:
            click.echo(f"Warning: Failed to initialize {name}: {e}", err=True)

    if not agents:
        click.echo("Error: No adapters available for comparison", err=True)
        sys.exit(1)

    # Run comparison
    results = runner.run_comparison(agents, tasks, max_tasks)

    # Save results
    if not output:
        output = f"comparison_{tasks}"

    runner.save_results(results, output)


@cli.command()
@click.option("--input", "-i", "input_file", required=True, help="Results JSON file to generate report from")
@click.option("--format", "-f", "fmt", type=click.Choice(["markdown", "html", "json"]), default="markdown", help="Report format")
@click.option("--output", "-o", help="Output filename (without extension)")
def report(input_file: str, fmt: str, output: str):
    """Generate a report from benchmark results."""
    import json

    path = Path(input_file)
    if not path.exists():
        click.echo(f"Error: File not found: {input_file}", err=True)
        sys.exit(1)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    generator = ReportGenerator()

    # Determine if it's a comparison or single result
    if isinstance(data, dict) and "adapters" in data:
        # Comparison format
        results = {}
        for adapter_name, adapter_data in data["adapters"].items():
            # Reconstruct TaskResult objects (simplified)
            results[adapter_name] = adapter_data["tasks"]
        generator.generate(results, format=fmt, filename=output)
    elif isinstance(data, list):
        # Single adapter format
        generator.generate(data, format=fmt, filename=output)
    else:
        click.echo("Error: Unrecognized results format", err=True)
        sys.exit(1)


@cli.command(name="list")
def list_benchmarks():
    """List all available benchmarks."""
    runner = BenchmarkRunner()
    benchmarks = runner.list_benchmarks()

    if not benchmarks:
        click.echo("No benchmarks found.")
        return

    click.echo("\nAvailable Benchmarks:")
    click.echo("=" * 60)

    for b in benchmarks:
        click.echo(f"\n  {b['name']}")
        click.echo(f"    Title: {b['title']}")
        click.echo(f"    Tasks: {b['task_count']}")
        if b['categories']:
            click.echo(f"    Categories: {', '.join(b['categories'])}")

    click.echo("\n" + "=" * 60)


def main():
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
