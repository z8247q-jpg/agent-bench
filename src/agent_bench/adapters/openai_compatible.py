"""OpenAI-compatible adapter - works with MiMo, DeepSeek, and other compatible APIs."""

import os
import time
from typing import Optional

from .base import AgentResponse, BaseAdapter


class OpenAICompatibleAdapter(BaseAdapter):
    """Adapter for OpenAI-compatible APIs (MiMo, DeepSeek, etc.)."""

    # Known providers with default configs
    PROVIDERS = {
        "mimo": {
            "base_url": "https://api.mimo.ai/v1",
            "default_model": "mimo-coder",
            "env_key": "MIMO_API_KEY",
        },
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "default_model": "deepseek-coder",
            "env_key": "DEEPSEEK_API_KEY",
        },
        "openai": {
            "base_url": "https://api.openai.com/v1",
            "default_model": "gpt-4",
            "env_key": "OPENAI_API_KEY",
        },
    }

    def __init__(self, provider: str = "openai", **kwargs):
        provider_config = self.PROVIDERS.get(provider, {})
        super().__init__(name=provider, **kwargs)

        self.provider = provider
        self.base_url = kwargs.get("base_url", provider_config.get("base_url", ""))
        self.model = kwargs.get("model", provider_config.get("default_model", "gpt-4"))
        self.api_key = kwargs.get("api_key") or os.environ.get(
            provider_config.get("env_key", "OPENAI_API_KEY"), ""
        )

    def execute(self, prompt: str, **kwargs) -> AgentResponse:
        """Execute a task using an OpenAI-compatible API."""
        try:
            import httpx
        except ImportError:
            return AgentResponse(
                content="",
                model=self.model,
                error="httpx not installed. Run: pip install httpx",
            )

        start_time = time.time()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": kwargs.get("model", self.model),
            "messages": [
                {"role": "system", "content": "You are a helpful coding assistant. Provide clean, working code."},
                {"role": "user", "content": prompt},
            ],
            "temperature": kwargs.get("temperature", 0.2),
            "max_tokens": kwargs.get("max_tokens", 4096),
        }

        try:
            with httpx.Client(timeout=kwargs.get("timeout", 120)) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

            latency_ms = (time.time() - start_time) * 1000
            usage = data.get("usage", {})

            return AgentResponse(
                content=data["choices"][0]["message"]["content"],
                model=data.get("model", self.model),
                tokens_used=usage.get("total_tokens", 0),
                input_tokens=usage.get("prompt_tokens", 0),
                output_tokens=usage.get("completion_tokens", 0),
                latency_ms=latency_ms,
                raw_response=data,
            )

        except Exception as e:
            return AgentResponse(
                content="",
                model=self.model,
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e),
            )

    def is_available(self) -> bool:
        """Check if the API is configured and reachable."""
        if not self.api_key:
            return False
        try:
            import httpx

            with httpx.Client(timeout=5) as client:
                response = client.get(f"{self.base_url}/models")
                return response.status_code == 200
        except Exception:
            return False
