"""Live integration tests for OpenRouter API.

Run with: pytest --run-openrouter-smoke -v

Requires OPENROUTER_API_KEY environment variable to be set.
Optional environment variables:
  - OPENROUTER_SMOKE_MODEL (default: openrouter/auto)
  - OPENROUTER_SMOKE_TIMEOUT (default: 15)
  - OPENROUTER_SMOKE_MAX_RETRIES (default: 2)
"""

import logging
import os
from dataclasses import replace

import pytest

from agents_pub.llm import OpenRouterConfig, RequestsOpenRouterClient

logger = logging.getLogger(__name__)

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
    config = live_client.config

    logger.info("="*70)
    logger.info("OpenRouter Live Smoke Test")
    logger.info("="*70)
    logger.info(f"Model:       {config.model}")
    logger.info(f"Base URL:    {config.base_url}")
    logger.info(f"Timeout:     {config.timeout}s")
    logger.info(f"Max Retries: {config.max_retries}")
    logger.info(f"Retry Delay: {config.base_delay}s - {config.max_delay}s")
    if config.site_url:
        logger.info(f"Site URL:    {config.site_url}")
    if config.site_name:
        logger.info(f"Site Name:   {config.site_name}")
    logger.info("-"*70)

    system_prompt = 'You are a helpful assistant.'
    user_prompt = 'Say "test successful" and nothing else.'

    logger.info(f"System:      {system_prompt}")
    logger.info(f"User:        {user_prompt}")
    logger.info(f"Max Tokens:  50")
    logger.info(f"Temperature: 0.0")
    logger.info("-"*70)
    logger.info("Calling API...")

    text, tokens = live_client.complete(
        system_prompt, user_prompt, max_tokens=50, temperature=0.0
    )

    logger.info("SUCCESS!")
    logger.info(f"Response:    {text}")
    logger.info(f"Tokens:      {tokens}")
    logger.info("="*70)

    # Just verify we got a non-empty response and token count
    assert isinstance(text, str), f"Expected string response, got {type(text)}"
    assert len(text) > 0, f"Expected non-empty response, got empty string"
    assert tokens > 0, f"Expected positive token count, got {tokens}"
