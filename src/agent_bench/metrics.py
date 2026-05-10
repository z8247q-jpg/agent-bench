"""Metrics calculation for benchmark results."""

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TaskResult:
    """Result of a single benchmark task."""

    task_id: str
    task_name: str
    category: str
    difficulty: str
    adapter_name: str
    response_content: str
    latency_ms: float
    tokens_used: int
    input_tokens: int
    output_tokens: int
    error: Optional[str] = None

    # Computed scores
    correctness_score: float = 0.0
    code_quality_score: float = 0.0
    completeness_score: float = 0.0
    overall_score: float = 0.0


@dataclass
class AdapterMetrics:
    """Aggregated metrics for an adapter across multiple tasks."""

    adapter_name: str
    total_tasks: int = 0
    successful_tasks: int = 0
    failed_tasks: int = 0

    avg_latency_ms: float = 0.0
    avg_tokens_used: float = 0.0
    avg_correctness: float = 0.0
    avg_code_quality: float = 0.0
    avg_completeness: float = 0.0
    avg_overall: float = 0.0

    total_latency_ms: float = 0.0
    total_tokens: int = 0

    by_difficulty: dict = field(default_factory=dict)
    by_category: dict = field(default_factory=dict)


class MetricsCalculator:
    """Calculates metrics from benchmark results."""

    # Keywords that indicate correct solutions
    CORRECTNESS_INDICATORS = {
        "code_generation": [
            r"def \w+",  # Has function definition
            r"class \w+",  # Has class definition
            r"return ",  # Has return statement
            r"import ",  # Has imports
        ],
        "bug_fix": [
            r"fix", r"correct", r"solution", r"resolved",
            r"def \w+", r"class \w+",
        ],
        "refactoring": [
            r"refactor", r"improve", r"clean", r"optimize",
            r"def \w+", r"class \w+",
        ],
        "architecture": [
            r"design", r"pattern", r"structure", r"module",
            r"class \w+", r"interface",
        ],
    }

    # Code quality indicators
    QUALITY_INDICATORS = [
        (r'"""[\s\S]*?"""', 2),  # Docstrings
        (r"'''[\s\S]*?'''", 2),  # Docstrings
        (r"# .+", 0.5),  # Comments
        (r"type:\s*\w+", 1),  # Type hints
        (r"-> \w+", 1),  # Return type hints
        (r"try:", 1),  # Error handling
        (r"except", 1),  # Error handling
        (r"logging", 0.5),  # Logging
    ]

    def score_task(self, task: dict, response_content: str, category: str) -> tuple[float, float, float]:
        """Score a task response.

        Returns:
            Tuple of (correctness, code_quality, completeness) scores 0-100.
        """
        correctness = self._score_correctness(response_content, category)
        quality = self._score_code_quality(response_content)
        completeness = self._score_completeness(task, response_content)

        return correctness, quality, completeness

    def _score_correctness(self, content: str, category: str) -> float:
        """Score correctness based on category-specific indicators."""
        if not content:
            return 0.0

        indicators = self.CORRECTNESS_INDICATORS.get(category, [])
        if not indicators:
            return 50.0  # Default if no indicators defined

        matches = sum(1 for pattern in indicators if re.search(pattern, content, re.IGNORECASE))
        return min(100.0, (matches / len(indicators)) * 100)

    def _score_code_quality(self, content: str) -> float:
        """Score code quality based on best practices indicators."""
        if not content:
            return 0.0

        score = 0.0
        for pattern, weight in self.QUALITY_INDICATORS:
            matches = len(re.findall(pattern, content))
            score += min(matches * weight, weight * 3)  # Cap per indicator

        # Normalize to 0-100
        max_possible = sum(w * 3 for _, w in self.QUALITY_INDICATORS)
        return min(100.0, (score / max_possible) * 100) if max_possible > 0 else 0.0

    def _score_completeness(self, task: dict, content: str) -> float:
        """Score completeness based on task requirements."""
        if not content:
            return 0.0

        requirements = task.get("requirements", [])
        if not requirements:
            # If no explicit requirements, check content length
            return min(100.0, len(content) / 20)

        met = sum(1 for req in requirements if self._check_requirement(req, content))
        return (met / len(requirements)) * 100

    def _check_requirement(self, requirement: str, content: str) -> bool:
        """Check if a requirement is met in the content."""
        # Simple keyword matching - can be enhanced with LLM evaluation
        keywords = requirement.lower().split()
        content_lower = content.lower()
        return all(kw in content_lower for kw in keywords if len(kw) > 3)

    def calculate_adapter_metrics(self, results: list[TaskResult]) -> AdapterMetrics:
        """Calculate aggregated metrics for an adapter."""
        if not results:
            return AdapterMetrics(adapter_name="unknown")

        metrics = AdapterMetrics(adapter_name=results[0].adapter_name)
        metrics.total_tasks = len(results)
        metrics.successful_tasks = sum(1 for r in results if not r.error)
        metrics.failed_tasks = metrics.total_tasks - metrics.successful_tasks

        successful = [r for r in results if not r.error]

        if successful:
            metrics.avg_latency_ms = sum(r.latency_ms for r in successful) / len(successful)
            metrics.avg_tokens_used = sum(r.tokens_used for r in successful) / len(successful)
            metrics.avg_correctness = sum(r.correctness_score for r in successful) / len(successful)
            metrics.avg_code_quality = sum(r.code_quality_score for r in successful) / len(successful)
            metrics.avg_completeness = sum(r.completeness_score for r in successful) / len(successful)
            metrics.avg_overall = sum(r.overall_score for r in successful) / len(successful)

        metrics.total_latency_ms = sum(r.latency_ms for r in results)
        metrics.total_tokens = sum(r.tokens_used for r in results)

        # Group by difficulty
        for result in results:
            diff = result.difficulty
            if diff not in metrics.by_difficulty:
                metrics.by_difficulty[diff] = []
            metrics.by_difficulty[diff].append(result)

        # Group by category
        for result in results:
            cat = result.category
            if cat not in metrics.by_category:
                metrics.by_category[cat] = []
            metrics.by_category[cat].append(result)

        return metrics
