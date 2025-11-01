"""
LLM provider abstraction with OpenRouter implementation.

This module provides a Protocol-based interface for LLM providers,
keeping HTTP details loosely coupled from the rest of the package.
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from typing import Protocol, Tuple

import requests

logger = logging.getLogger(__name__)


class LLMProvider(Protocol):
    """Protocol for LLM providers.

    Any object implementing this interface can be used by PersonaSummarizer
    without coupling to specific HTTP libraries or API details.
    """

    model_name: str

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> Tuple[str, int]:
        """Generate completion.

        Args:
            system_prompt: System prompt for the model
            user_prompt: User prompt for the model
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0-1.0)

        Returns:
            Tuple of (response_text, token_count)

        Raises:
            OpenRouterError: If generation fails
        """
        ...


class OpenRouterError(RuntimeError):
    """Errors from OpenRouter API calls."""
    pass


@dataclass(slots=True)
class OpenRouterConfig:
    """Configuration for OpenRouter API client.

    Attributes:
        api_key: OpenRouter API key (required)
        model: Model identifier (e.g., "anthropic/claude-3.5-sonnet")
        base_url: API base URL
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts
        base_delay: Initial retry delay in seconds
        max_delay: Maximum retry delay in seconds (caps exponential backoff)
        site_url: Optional site URL (sent as HTTP-Referer header)
        site_name: Optional site name (sent as X-Title header)
    """

    api_key: str
    model: str = "anthropic/claude-3.5-sonnet"
    base_url: str = "https://openrouter.ai/api/v1"
    timeout: float = 60.0
    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    site_url: str | None = None
    site_name: str | None = None

    @classmethod
    def from_env(cls) -> OpenRouterConfig:
        """Load configuration from environment variables.

        Environment variables:
            OPENROUTER_API_KEY: API key (required)
            OPENROUTER_MODEL: Model identifier
            OPENROUTER_BASE_URL: API base URL
            OPENROUTER_TIMEOUT: Request timeout in seconds
            OPENROUTER_MAX_RETRIES: Maximum retry attempts
            OPENROUTER_SITE_URL: Site URL for tracking
            OPENROUTER_SITE_NAME: Site name for tracking

        Returns:
            OpenRouterConfig instance

        Raises:
            OpenRouterError: If OPENROUTER_API_KEY is not set
        """
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise OpenRouterError(
                "OPENROUTER_API_KEY environment variable not set. "
                "Please set it in your .env file or environment."
            )

        return cls(
            api_key=api_key,
            model=os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet"),
            base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
            timeout=float(os.getenv("OPENROUTER_TIMEOUT", "60.0")),
            max_retries=int(os.getenv("OPENROUTER_MAX_RETRIES", "3")),
            site_url=os.getenv("OPENROUTER_SITE_URL"),
            site_name=os.getenv("OPENROUTER_SITE_NAME"),
        )


class RequestsOpenRouterClient:
    """OpenRouter API client using requests library.

    Implements the LLMProvider protocol with retry logic and exponential backoff.
    Each instance owns its own requests.Session for connection pooling.
    """

    def __init__(
        self,
        config: OpenRouterConfig,
        session: requests.Session | None = None,
    ):
        """Initialize client with configuration.

        Args:
            config: OpenRouter configuration
            session: Optional requests Session (creates new one if None)
        """
        self.config = config
        self.session = session or requests.Session()

    @property
    def model_name(self) -> str:
        """Return the model identifier."""
        return self.config.model

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> Tuple[str, int]:
        """Generate completion with retry logic.

        Implements exponential backoff for retryable errors (429, 5xx).
        Captures and truncates error responses for debugging.

        Args:
            system_prompt: System prompt for the model
            user_prompt: User prompt for the model
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0-1.0)

        Returns:
            Tuple of (response_text, token_count)

        Raises:
            OpenRouterError: If all retries fail or non-retryable error occurs
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        payload = {
            "model": self.config.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

        # Add optional tracking headers
        if self.config.site_url:
            headers["HTTP-Referer"] = self.config.site_url
        if self.config.site_name:
            headers["X-Title"] = self.config.site_name

        last_error = None

        for attempt in range(self.config.max_retries):
            try:
                logger.info(
                    f"OpenRouter API call attempt {attempt + 1}/{self.config.max_retries}"
                )

                resp = self.session.post(
                    f"{self.config.base_url}/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=self.config.timeout,
                )
                resp.raise_for_status()
                data = resp.json()

                # Validate response structure
                if "choices" not in data or not data["choices"]:
                    raise OpenRouterError(
                        f"Invalid response structure (no choices): {str(data)[:200]}"
                    )

                # Extract response text and token count
                choice = data["choices"][0]
                if "message" not in choice or "content" not in choice["message"]:
                    raise OpenRouterError(
                        f"Invalid choice structure: {str(choice)[:200]}"
                    )

                text = choice["message"]["content"]
                usage = data.get("usage", {})
                tokens = usage.get("total_tokens", 0)

                logger.info(f"API call succeeded: {tokens} tokens used")
                return (text, tokens)

            except requests.HTTPError as exc:
                # HTTP error - check if retryable
                status = exc.response.status_code
                body_snippet = exc.response.text[:500]  # Truncate for safety

                last_error = OpenRouterError(
                    f"HTTP {status} from OpenRouter: {body_snippet}"
                )

                # Retry on rate limit or server errors
                is_retryable = status in (429, 500, 502, 503, 504)

                if is_retryable and attempt < self.config.max_retries - 1:
                    # Exponential backoff with cap
                    delay = min(
                        self.config.base_delay * (2 ** attempt),
                        self.config.max_delay,
                    )
                    logger.warning(
                        f"Retryable HTTP {status}, retrying in {delay}s..."
                    )
                    time.sleep(delay)
                    continue

                # Non-retryable or out of retries
                logger.error(f"HTTP error (attempt {attempt + 1}): {last_error}")
                raise last_error

            except (requests.RequestException, ValueError, KeyError) as exc:
                # Network error, JSON decode error, or missing keys
                last_error = OpenRouterError(
                    f"Request failed: {type(exc).__name__}: {exc}"
                )

                if attempt < self.config.max_retries - 1:
                    delay = min(
                        self.config.base_delay * (2 ** attempt),
                        self.config.max_delay,
                    )
                    logger.warning(f"Request failed, retrying in {delay}s...")
                    time.sleep(delay)
                    continue

                logger.error(f"Request error (attempt {attempt + 1}): {last_error}")
                raise last_error

        # Should not reach here, but just in case
        raise last_error or OpenRouterError("All retries exhausted")


# Global client cache
_default_client: LLMProvider | None = None


def get_client(config: OpenRouterConfig | None = None) -> LLMProvider:
    """Get or create OpenRouter client.

    Factory function that returns a cached client instance when called without
    arguments, or creates a new instance when given a config.

    Args:
        config: Optional config to override default (bypasses cache)

    Returns:
        LLMProvider instance

    Raises:
        OpenRouterError: If default client creation fails (missing API key)

    Thread Safety:
        This function is NOT thread-safe. The global client caching means
        concurrent calls may create multiple clients. If thread safety is
        needed, either:
        - Create per-thread clients explicitly
        - Use external synchronization
        - Call get_client(config) to bypass cache
    """
    global _default_client

    # If config provided, bypass cache and create new client
    if config is not None:
        return RequestsOpenRouterClient(config)

    # Otherwise, use cached client (create if needed)
    if _default_client is None:
        _default_client = RequestsOpenRouterClient(OpenRouterConfig.from_env())

    return _default_client


def reset_client() -> None:
    """Clear the cached default client.

    This is primarily useful for testing, where you may want to force
    recreation of the client with different environment variables.

    Example:
        >>> reset_client()  # Clear cache
        >>> os.environ['OPENROUTER_MODEL'] = 'new-model'
        >>> client = get_client()  # Gets new client with new env
    """
    global _default_client
    _default_client = None
