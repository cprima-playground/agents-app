"""Live integration tests for OpenRouter API.

Run with: pytest --run-openrouter-smoke

Requires OPENROUTER_API_KEY environment variable to be set.
Optional environment variables:
  - OPENROUTER_SMOKE_MODEL (default: openrouter/auto)
  - OPENROUTER_SMOKE_TIMEOUT (default: 15)
  - OPENROUTER_SMOKE_MAX_RETRIES (default: 2)
"""

import os
from dataclasses import replace

import pytest

from agents_pub.llm import OpenRouterConfig, RequestsOpenRouterClient

pytestmark = pytest.mark.external


@pytest.fixture
def live_client(request):
    """Create live OpenRouter client for smoke testing.

    Skips test if:
    - --run-openrouter-smoke flag not provided
    - OPENROUTER_API_KEY not set in environment
    """
    if not request.config.getoption('--run-openrouter-smoke'):
        pytest.skip('pass --run-openrouter-smoke to run live OpenRouter smoke test')

    if 'OPENROUTER_API_KEY' not in os.environ:
        pytest.skip('OPENROUTER_API_KEY environment variable not set')

    base_config = OpenRouterConfig.from_env()
    config = replace(
        base_config,
        model=os.getenv('OPENROUTER_SMOKE_MODEL', 'openrouter/auto'),
        timeout=float(os.getenv('OPENROUTER_SMOKE_TIMEOUT', '15')),
        max_retries=int(os.getenv('OPENROUTER_SMOKE_MAX_RETRIES', '2')),
    )
    return RequestsOpenRouterClient(config)


def test_openrouter_live_smoke(live_client):
    """Smoke test to verify OpenRouter API integration works."""
    system_prompt = 'You are a helpful assistant.'
    user_prompt = 'Say "test successful" and nothing else.'
    text, tokens = live_client.complete(
        system_prompt, user_prompt, max_tokens=50, temperature=0.0
    )
    # Just verify we got a non-empty response and token count
    assert isinstance(text, str), f"Expected string response, got {type(text)}"
    assert len(text) > 0, f"Expected non-empty response, got empty string"
    assert tokens > 0, f"Expected positive token count, got {tokens}"
    print(f"\nSmoke test passed! Response: {text[:100]}, Tokens: {tokens}")
