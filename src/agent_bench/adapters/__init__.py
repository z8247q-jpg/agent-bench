"""Adapter implementations for different AI agents."""

from .base import BaseAdapter
from .claude_code import ClaudeCodeAdapter
from .openai_compatible import OpenAICompatibleAdapter

__all__ = ["BaseAdapter", "ClaudeCodeAdapter", "OpenAICompatibleAdapter"]
