"""Report generation - outputs results in Markdown, HTML, and JSON formats."""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from .metrics import AdapterMetrics, MetricsCalculator, TaskResult


class ReportGenerator:
    """Generates benchmark reports in various formats."""

    def __init__(self, output_dir: str = "results"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.metrics = MetricsCalculator()

    def generate(
        self,
        results: list[TaskResult] | dict[str, list[TaskResult]],
        format: str = "markdown",
        filename: Optional[str] = None,
    ) -> str:
        """Generate a report in the specified format.

        Args:
            results: Task results (list or dict of lists for comparison).
            format: Output format ('markdown', 'html', 'json').
            filename: Output filename (without extension). Auto-generated if None.

        Returns:
            Path to the generated report file.
        """
        if format == "markdown":
            content = self._generate_markdown(results)
            ext = "md"
        elif format == "html":
            content = self._generate_html(results)
            ext = "html"
        elif format == "json":
            content = self._generate_json(results)
            ext = "json"
        else:
            raise ValueError(f"Unsupported format: {format}")

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}"

        output_path = self.output_dir / f"{filename}.{ext}"

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        print(f"Report generated: {output_path}")
        return str(output_path)

    def _generate_markdown(self, results) -> str:
        """Generate Markdown report."""
        lines = [
            "# AgentBench Report",
            "",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]

        if isinstance(results, dict):
            # Comparison report
            lines.extend([
                "## Comparison Summary",
                "",
                "| Adapter | Tasks | Success | Overall | Correctness | Quality | Latency |",
                "|---------|-------|---------|---------|-------------|---------|---------|",
            ])

            for adapter_name, adapter_results in results.items():
                m = self.metrics.calculate_adapter_metrics(adapter_results)
                lines.append(
                    f"| {adapter_name} | {m.total_tasks} | {m.successful_tasks} | "
                    f"{m.avg_overall:.1f} | {m.avg_correctness:.1f} | "
                    f"{m.avg_code_quality:.1f} | {m.avg_latency_ms:.0f}ms |"
                )

            lines.extend(["", "## Detailed Results", ""])

            for adapter_name, adapter_results in results.items():
                lines.extend(self._adapter_section_markdown(adapter_name, adapter_results))
        else:
            # Single adapter report
            m = self.metrics.calculate_adapter_metrics(results)
            lines.extend([
                "## Summary",
                "",
                f"- **Adapter:** {m.adapter_name}",
                f"- **Tasks:** {m.total_tasks} (Success: {m.successful_tasks}, Failed: {m.failed_tasks})",
                f"- **Average Overall Score:** {m.avg_overall:.1f}/100",
                f"- **Average Latency:** {m.avg_latency_ms:.0f}ms",
                "",
                "## Scores",
                "",
                "| Metric | Score |",
                "|--------|-------|",
                f"| Correctness | {m.avg_correctness:.1f}/100 |",
                f"| Code Quality | {m.avg_code_quality:.1f}/100 |",
                f"| Completeness | {m.avg_completeness:.1f}/100 |",
                f"| **Overall** | **{m.avg_overall:.1f}/100** |",
                "",
                "## Task Details",
                "",
                "| Task | Category | Difficulty | Score | Latency | Tokens |",
                "|------|----------|------------|-------|---------|--------|",
            ])

            for r in results:
                status = "ERROR" if r.error else f"{r.overall_score:.1f}"
                lines.append(
                    f"| {r.task_name} | {r.category} | {r.difficulty} | "
                    f"{status} | {r.latency_ms:.0f}ms | {r.tokens_used} |"
                )

        return "\n".join(lines)

    def _adapter_section_markdown(self, adapter_name: str, results: list[TaskResult]) -> list[str]:
        """Generate Markdown section for a single adapter."""
        m = self.metrics.calculate_adapter_metrics(results)

        lines = [
            f"### {adapter_name}",
            "",
            f"Overall: {m.avg_overall:.1f}/100 | "
            f"Correctness: {m.avg_correctness:.1f} | "
            f"Quality: {m.avg_code_quality:.1f} | "
            f"Latency: {m.avg_latency_ms:.0f}ms",
            "",
            "| Task | Category | Difficulty | Score | Latency | Tokens |",
            "|------|----------|------------|-------|---------|--------|",
        ]

        for r in results:
            status = "ERROR" if r.error else f"{r.overall_score:.1f}"
            lines.append(
                f"| {r.task_name} | {r.category} | {r.difficulty} | "
                f"{status} | {r.latency_ms:.0f}ms | {r.tokens_used} |"
            )

        lines.append("")
        return lines

    def _generate_html(self, results) -> str:
        """Generate HTML report."""
        if isinstance(results, dict):
            return self._html_comparison(results)
        else:
            return self._html_single(results)

    def _html_single(self, results: list[TaskResult]) -> str:
        """Generate HTML report for a single adapter."""
        m = self.metrics.calculate_adapter_metrics(results)

        rows = ""
        for r in results:
            status_class = "error" if r.error else "success"
            score = "ERROR" if r.error else f"{r.overall_score:.1f}"
            rows += f"""
            <tr class="{status_class}">
                <td>{r.task_name}</td>
                <td>{r.category}</td>
                <td>{r.difficulty}</td>
                <td>{score}</td>
                <td>{r.latency_ms:.0f}ms</td>
                <td>{r.tokens_used}</td>
            </tr>"""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>AgentBench Report - {m.adapter_name}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; background: #f5f5f5; }}
        h1 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }}
        h2 {{ color: #555; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin: 20px 0; }}
        .card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .card h3 {{ margin: 0 0 10px 0; color: #666; font-size: 14px; }}
        .card .value {{ font-size: 28px; font-weight: bold; color: #007bff; }}
        table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        th {{ background: #007bff; color: white; padding: 12px; text-align: left; }}
        td {{ padding: 10px 12px; border-bottom: 1px solid #eee; }}
        tr:hover {{ background: #f8f9fa; }}
        .error td {{ color: #dc3545; }}
        .success td {{ color: #28a745; }}
        .footer {{ text-align: center; margin-top: 30px; color: #888; font-size: 12px; }}
    </style>
</head>
<body>
    <h1>AgentBench Report</h1>
    <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

    <div class="summary">
        <div class="card">
            <h3>Adapter</h3>
            <div class="value">{m.adapter_name}</div>
        </div>
        <div class="card">
            <h3>Overall Score</h3>
            <div class="value">{m.avg_overall:.1f}</div>
        </div>
        <div class="card">
            <h3>Tasks Completed</h3>
            <div class="value">{m.successful_tasks}/{m.total_tasks}</div>
        </div>
        <div class="card">
            <h3>Avg Latency</h3>
            <div class="value">{m.avg_latency_ms:.0f}ms</div>
        </div>
    </div>

    <h2>Task Results</h2>
    <table>
        <thead>
            <tr>
                <th>Task</th>
                <th>Category</th>
                <th>Difficulty</th>
                <th>Score</th>
                <th>Latency</th>
                <th>Tokens</th>
            </tr>
        </thead>
        <tbody>
            {rows}
        </tbody>
    </table>

    <div class="footer">
        <p>Generated by AgentBench v0.1.0</p>
    </div>
</body>
</html>"""

    def _html_comparison(self, all_results: dict[str, list[TaskResult]]) -> str:
        """Generate HTML comparison report."""
        summary_rows = ""
        for adapter_name, results in all_results.items():
            m = self.metrics.calculate_adapter_metrics(results)
            summary_rows += f"""
            <tr>
                <td><strong>{adapter_name}</strong></td>
                <td>{m.total_tasks}</td>
                <td>{m.successful_tasks}</td>
                <td>{m.avg_overall:.1f}</td>
                <td>{m.avg_correctness:.1f}</td>
                <td>{m.avg_code_quality:.1f}</td>
                <td>{m.avg_latency_ms:.0f}ms</td>
            </tr>"""

        detail_sections = ""
        for adapter_name, results in all_results.items():
            m = self.metrics.calculate_adapter_metrics(results)
            rows = ""
            for r in results:
                score = "ERROR" if r.error else f"{r.overall_score:.1f}"
                rows += f"""
                <tr>
                    <td>{r.task_name}</td>
                    <td>{r.category}</td>
                    <td>{r.difficulty}</td>
                    <td>{score}</td>
                    <td>{r.latency_ms:.0f}ms</td>
                    <td>{r.tokens_used}</td>
                </tr>"""

            detail_sections += f"""
            <h3>{adapter_name} (Overall: {m.avg_overall:.1f})</h3>
            <table>
                <thead>
                    <tr><th>Task</th><th>Category</th><th>Difficulty</th><th>Score</th><th>Latency</th><th>Tokens</th></tr>
                </thead>
                <tbody>{rows}</tbody>
            </table>"""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>AgentBench Comparison Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; background: #f5f5f5; }}
        h1 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }}
        h2, h3 {{ color: #555; }}
        table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin: 15px 0; }}
        th {{ background: #007bff; color: white; padding: 12px; text-align: left; }}
        td {{ padding: 10px 12px; border-bottom: 1px solid #eee; }}
        tr:hover {{ background: #f8f9fa; }}
        .footer {{ text-align: center; margin-top: 30px; color: #888; font-size: 12px; }}
    </style>
</head>
<body>
    <h1>AgentBench Comparison Report</h1>
    <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

    <h2>Summary</h2>
    <table>
        <thead>
            <tr>
                <th>Adapter</th>
                <th>Tasks</th>
                <th>Success</th>
                <th>Overall</th>
                <th>Correctness</th>
                <th>Quality</th>
                <th>Latency</th>
            </tr>
        </thead>
        <tbody>
            {summary_rows}
        </tbody>
    </table>

    <h2>Detailed Results</h2>
    {detail_sections}

    <div class="footer">
        <p>Generated by AgentBench v0.1.0</p>
    </div>
</body>
</html>"""

    def _generate_json(self, results) -> str:
        """Generate JSON report."""
        if isinstance(results, dict):
            data = {
                "generated_at": datetime.now().isoformat(),
                "adapters": {},
            }
            for adapter_name, adapter_results in results.items():
                m = self.metrics.calculate_adapter_metrics(adapter_results)
                data["adapters"][adapter_name] = {
                    "summary": {
                        "total_tasks": m.total_tasks,
                        "successful_tasks": m.successful_tasks,
                        "avg_overall": m.avg_overall,
                        "avg_correctness": m.avg_correctness,
                        "avg_code_quality": m.avg_code_quality,
                        "avg_latency_ms": m.avg_latency_ms,
                        "total_tokens": m.total_tokens,
                    },
                    "tasks": [
                        {
                            "task_id": r.task_id,
                            "task_name": r.task_name,
                            "category": r.category,
                            "difficulty": r.difficulty,
                            "overall_score": r.overall_score,
                            "latency_ms": r.latency_ms,
                            "tokens_used": r.tokens_used,
                            "error": r.error,
                        }
                        for r in adapter_results
                    ],
                }
        else:
            m = self.metrics.calculate_adapter_metrics(results)
            data = {
                "generated_at": datetime.now().isoformat(),
                "adapter": m.adapter_name,
                "summary": {
                    "total_tasks": m.total_tasks,
                    "successful_tasks": m.successful_tasks,
                    "avg_overall": m.avg_overall,
                    "avg_correctness": m.avg_correctness,
                    "avg_code_quality": m.avg_code_quality,
                    "avg_latency_ms": m.avg_latency_ms,
                    "total_tokens": m.total_tokens,
                },
                "tasks": [
                    {
                        "task_id": r.task_id,
                        "task_name": r.task_name,
                        "category": r.category,
                        "difficulty": r.difficulty,
                        "overall_score": r.overall_score,
                        "latency_ms": r.latency_ms,
                        "tokens_used": r.tokens_used,
                        "error": r.error,
                    }
                    for r in results
                ],
            }

        return json.dumps(data, indent=2, ensure_ascii=False)
