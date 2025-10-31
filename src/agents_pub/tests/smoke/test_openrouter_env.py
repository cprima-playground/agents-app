"""
Smoke tests for OpenRouter configuration.

Ensures the project-critical environment variable is present before
any integration with the OpenRouter API runs.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

# Attempt to load .env automatically so local smoke tests pass without manual export.
try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback if python-dotenv missing
    load_dotenv = None

# Load environment variables from repo root .env if available and not already loaded.
if load_dotenv:
    project_root = Path(__file__).resolve().parents[4]
    dotenv_path = project_root / ".env"
    if dotenv_path.exists():
        load_dotenv(dotenv_path, override=False)

# Environment variable required by agents-pub for OpenRouter access.
ENV_VAR_NAME = "OPENROUTER_API_KEY"
DEFAULT_SENTINELS = {"", "example", "changeme", "YOUR_API_KEY"}


@pytest.mark.smoke
def test_openrouter_api_key_is_configured() -> None:
    """
    Verify the OpenRouter API key environment variable is set and not a placeholder.
    """
    api_key = os.getenv(ENV_VAR_NAME)

    assert api_key is not None, (
        f"{ENV_VAR_NAME} is not set. Configure it in your shell or .env "
        "before running OpenRouter-dependent workflows."
    )

    trimmed_key = api_key.strip()
    assert trimmed_key not in DEFAULT_SENTINELS, (
        f"{ENV_VAR_NAME} appears to be a placeholder value ({trimmed_key!r}). "
        "Replace it with a valid key generated at https://openrouter.ai/settings/keys."
    )

    assert len(trimmed_key) >= 20, (
        f"{ENV_VAR_NAME} looks unusually short ({len(trimmed_key)} characters). "
        "Double-check that you copied the full key."
    )
