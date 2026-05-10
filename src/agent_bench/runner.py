"""Benchmark runner - orchestrates test execution."""

import json
import time
from pathlib import Path
from typing import Optional

from .adapters.base import BaseAdapter
from .metrics import MetricsCalculator, TaskResult
from .report import ReportGenerator


class BenchmarkRunner:
    """Runs benchmarks against AI agents."""

    def __init__(self, benchmarks_dir: str = "benchmarks", results_dir: str = "results"):
        self.benchmarks_dir = Path(benchmarks_dir)
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.metrics = MetricsCalculator()

    def load_benchmark(self, name: str) -> list[dict]:
        """Load a benchmark file by name.

        Args:
            name: Benchmark name (without .json extension)

        Returns:
            List of task dictionaries.
        """
        path = self.benchmarks_dir / f"{name}.json"
        if not path.exists():
            raise FileNotFoundError(f"Benchmark not found: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return data.get("tasks", [])

    def list_benchmarks(self) -> list[dict]:
        """List all available benchmarks.

        Returns:
            List of benchmark info dictionaries.
        """
        benchmarks = []
        for path in sorted(self.benchmarks_dir.glob("*.json")):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            benchmarks.append({
                "name": path.stem,
                "title": data.get("title", path.stem),
                "description": data.get("description", ""),
                "task_count": len(data.get("tasks", [])),
                "categories": list(set(t.get("category", "") for t in data.get("tasks", []))),
            })
        return benchmarks

    def run_task(self, adapter: BaseAdapter, task: dict) -> TaskResult:
        """Run a single benchmark task.

        Args:
            adapter: The AI agent adapter to use.
            task: The task dictionary.

        Returns:
            TaskResult with scores and metrics.
        """
        prompt = task.get("prompt", "")
        category = task.get("category", "unknown")

        # Execute the task
        response = adapter.execute(prompt)

        # Score the response
        correctness, quality, completeness = self.metrics.score_task(
            task, response.content, category
        )

        # Calculate overall score (weighted average)
        overall = (correctness * 0.5 + quality * 0.2 + completeness * 0.3)

        return TaskResult(
            task_id=task.get("id", "unknown"),
            task_name=task.get("name", "Unknown Task"),
            category=category,
            difficulty=task.get("difficulty", "medium"),
            adapter_name=adapter.name,
            response_content=response.content,
            latency_ms=response.latency_ms,
            tokens_used=response.tokens_used,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            error=response.error,
            correctness_score=correctness,
            code_quality_score=quality,
            completeness_score=completeness,
            overall_score=overall,
        )

    def run_benchmark(
        self,
        adapter: BaseAdapter,
        benchmark_name: str,
        max_tasks: Optional[int] = None,
    ) -> list[TaskResult]:
        """Run all tasks in a benchmark.

        Args:
            adapter: The AI agent adapter to use.
            benchmark_name: Name of the benchmark to run.
            max_tasks: Maximum number of tasks to run (None for all).

        Returns:
            List of TaskResult objects.
        """
        tasks = self.load_benchmark(benchmark_name)

        if max_tasks:
            tasks = tasks[:max_tasks]

        results = []
        total = len(tasks)

        print(f"\n{'='*60}")
        print(f"Running benchmark: {benchmark_name}")
        print(f"Adapter: {adapter.name}")
        print(f"Tasks: {total}")
        print(f"{'='*60}\n")

        for i, task in enumerate(tasks, 1):
            task_name = task.get("name", f"Task {i}")
            print(f"[{i}/{total}] {task_name}...", end=" ", flush=True)

            result = self.run_task(adapter, task)
            results.append(result)

            if result.error:
                print(f"ERROR: {result.error[:50]}")
            else:
                print(f"Score: {result.overall_score:.1f} | "
                      f"Latency: {result.latency_ms:.0f}ms | "
                      f"Tokens: {result.tokens_used}")

        # Calculate and display summary
        metrics = self.metrics.calculate_adapter_metrics(results)
        self._print_summary(metrics)

        return results

    def run_comparison(
        self,
        adapters: list[BaseAdapter],
        benchmark_name: str,
        max_tasks: Optional[int] = None,
    ) -> dict[str, list[TaskResult]]:
        """Run the same benchmark across multiple adapters for comparison.

        Args:
            adapters: List of adapters to compare.
            benchmark_name: Name of the benchmark to run.
            max_tasks: Maximum number of tasks per adapter.

        Returns:
            Dictionary mapping adapter names to their results.
        """
        all_results = {}

        for adapter in adapters:
            print(f"\n{'#'*60}")
            print(f"Testing adapter: {adapter.name}")
            print(f"{'#'*60}")

            if not adapter.is_available():
                print(f"WARNING: {adapter.name} is not available, skipping...")
                continue

            results = self.run_benchmark(adapter, benchmark_name, max_tasks)
            all_results[adapter.name] = results

        # Print comparison table
        if len(all_results) > 1:
            self._print_comparison(all_results)

        return all_results

    def save_results(self, results: list[TaskResult] | dict[str, list[TaskResult]], filename: str):
        """Save results to a JSON file.

        Args:
            results: Task results (list or dict of lists).
            filename: Output filename (without extension).
        """
        output_path = self.results_dir / f"{filename}.json"

        if isinstance(results, dict):
            data = {
                adapter_name: [self._result_to_dict(r) for r in adapter_results]
                for adapter_name, adapter_results in results.items()
            }
        else:
            data = [self._result_to_dict(r) for r in results]

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"\nResults saved to: {output_path}")

    def _result_to_dict(self, result: TaskResult) -> dict:
        """Convert a TaskResult to a dictionary."""
        return {
            "task_id": result.task_id,
            "task_name": result.task_name,
            "category": result.category,
            "difficulty": result.difficulty,
            "adapter_name": result.adapter_name,
            "latency_ms": result.latency_ms,
            "tokens_used": result.tokens_used,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
            "correctness_score": result.correctness_score,
            "code_quality_score": result.code_quality_score,
            "completeness_score": result.completeness_score,
            "overall_score": result.overall_score,
            "error": result.error,
        }

    def _print_summary(self, metrics):
        """Print a summary of adapter metrics."""
        print(f"\n{'='*60}")
        print(f"Summary: {metrics.adapter_name}")
        print(f"{'='*60}")
        print(f"Tasks: {metrics.total_tasks} | "
              f"Success: {metrics.successful_tasks} | "
              f"Failed: {metrics.failed_tasks}")
        print(f"Avg Latency: {metrics.avg_latency_ms:.0f}ms | "
              f"Avg Tokens: {metrics.avg_tokens_used:.0f}")
        print(f"Scores (avg):")
        print(f"  Correctness:  {metrics.avg_correctness:.1f}/100")
        print(f"  Code Quality: {metrics.avg_code_quality:.1f}/100")
        print(f"  Completeness: {metrics.avg_completeness:.1f}/100")
        print(f"  Overall:      {metrics.avg_overall:.1f}/100")

    def _print_comparison(self, all_results: dict[str, list[TaskResult]]):
        """Print a comparison table for multiple adapters."""
        print(f"\n{'='*70}")
        print("COMPARISON RESULTS")
        print(f"{'='*70}")

        # Header
        print(f"\n{'Adapter':<15} {'Tasks':<8} {'Success':<10} {'Overall':<10} "
              f"{'Correct':<10} {'Quality':<10} {'Latency':<10}")
        print("-" * 70)

        # Rows
        for adapter_name, results in all_results.items():
            metrics = self.metrics.calculate_adapter_metrics(results)
            print(f"{adapter_name:<15} "
                  f"{metrics.total_tasks:<8} "
                  f"{metrics.successful_tasks:<10} "
                  f"{metrics.avg_overall:<10.1f} "
                  f"{metrics.avg_correctness:<10.1f} "
                  f"{metrics.avg_code_quality:<10.1f} "
                  f"{metrics.avg_latency_ms:<10.0f}ms")
