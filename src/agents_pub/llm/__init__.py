"""
LLM client abstractions and prompt management.

This module provides a Protocol-based interface for working with LLM providers,
keeping HTTP details loosely coupled from the rest of the package.

The primary exports are:
- LLMProvider: Protocol defining the provider interface
- OpenRouterConfig: Configuration for OpenRouter API
- RequestsOpenRouterClient: Concrete OpenRouter implementation
- get_client(): Factory function for obtaining a provider instance
- reset_client(): Clear cached client (useful for testing)
"""

from .provider import (
    LLMProvider,
    OpenRouterConfig,
    OpenRouterError,
    RequestsOpenRouterClient,
    get_client,
    reset_client,
)

__all__ = [
    "LLMProvider",
    "OpenRouterConfig",
    "OpenRouterError",
    "RequestsOpenRouterClient",
    "get_client",
    "reset_client",
]
