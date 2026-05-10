"""Base adapter interface for AI agents."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AgentResponse:
    """Response from an AI agent."""

    content: str
    model: str
    tokens_used: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    raw_response: Optional[dict] = None
    error: Optional[str] = None


class BaseAdapter(ABC):
    """Base class for AI agent adapters."""

    def __init__(self, name: str, **kwargs):
        self.name = name
        self.config = kwargs

    @abstractmethod
    def execute(self, prompt: str, **kwargs) -> AgentResponse:
        """Execute a task and return the agent's response.

        Args:
            prompt: The task prompt to send to the agent.
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            AgentResponse with the agent's output and metadata.
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this adapter is available and configured.

        Returns:
            True if the adapter can be used, False otherwise.
        """
        pass

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}')"
