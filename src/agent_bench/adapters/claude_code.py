"""Claude Code adapter - executes tasks via Claude Code CLI."""

import json
import subprocess
import time

from .base import AgentResponse, BaseAdapter


class ClaudeCodeAdapter(BaseAdapter):
    """Adapter for Claude Code CLI."""

    def __init__(self, **kwargs):
        super().__init__(name="claude-code", **kwargs)
        self.cli_path = kwargs.get("cli_path", "claude")

    def execute(self, prompt: str, **kwargs) -> AgentResponse:
        """Execute a task using Claude Code CLI."""
        start_time = time.time()

        try:
            cmd = [
                self.cli_path,
                "--print",  # Non-interactive mode
                "--output-format", "json",
                "--max-turns", str(kwargs.get("max_turns", 5)),
                prompt,
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=kwargs.get("timeout", 120),
            )

            latency_ms = (time.time() - start_time) * 1000

            if result.returncode != 0:
                return AgentResponse(
                    content="",
                    model="claude",
                    latency_ms=latency_ms,
                    error=result.stderr or f"Exit code: {result.returncode}",
                )

            try:
                data = json.loads(result.stdout)
                content = data.get("result", result.stdout)
                usage = data.get("usage", {})
            except json.JSONDecodeError:
                content = result.stdout
                usage = {}

            return AgentResponse(
                content=content,
                model="claude-sonnet-4-20250514",
                tokens_used=usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
                latency_ms=latency_ms,
                raw_response=data if "data" in dir() else None,
            )

        except subprocess.TimeoutExpired:
            return AgentResponse(
                content="",
                model="claude",
                latency_ms=(time.time() - start_time) * 1000,
                error="Execution timed out",
            )
        except Exception as e:
            return AgentResponse(
                content="",
                model="claude",
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e),
            )

    def is_available(self) -> bool:
        """Check if Claude Code CLI is available."""
        try:
            result = subprocess.run(
                [self.cli_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
