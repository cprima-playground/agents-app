"""
Tests for LLM provider module.

Tests cover configuration loading, HTTP client behavior, retry logic,
error handling, and factory patterns without hitting real APIs.
"""

import os
import time
from unittest.mock import Mock, patch

import pytest
import requests

from ...llm import (
    LLMProvider,
    OpenRouterConfig,
    OpenRouterError,
    RequestsOpenRouterClient,
    get_client,
    reset_client,
)


# ==============================================================================
# Configuration Tests
# ==============================================================================


def test_openrouter_config_from_env(monkeypatch):
    """Test loading config from environment variables."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-123")
    monkeypatch.setenv("OPENROUTER_MODEL", "test/model")
    monkeypatch.setenv("OPENROUTER_BASE_URL", "https://test.example.com")
    monkeypatch.setenv("OPENROUTER_TIMEOUT", "30.0")
    monkeypatch.setenv("OPENROUTER_MAX_RETRIES", "5")
    monkeypatch.setenv("OPENROUTER_SITE_URL", "https://mysite.com")
    monkeypatch.setenv("OPENROUTER_SITE_NAME", "MyApp")

    config = OpenRouterConfig.from_env()

    assert config.api_key == "test-key-123"
    assert config.model == "test/model"
    assert config.base_url == "https://test.example.com"
    assert config.timeout == 30.0
    assert config.max_retries == 5
    assert config.site_url == "https://mysite.com"
    assert config.site_name == "MyApp"


def test_openrouter_config_from_env_missing_api_key(monkeypatch):
    """Test that missing API key raises error."""
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    with pytest.raises(OpenRouterError, match="OPENROUTER_API_KEY"):
        OpenRouterConfig.from_env()


def test_openrouter_config_from_env_with_defaults(monkeypatch):
    """Test that defaults are used when env vars not set."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    # Clear all other env vars
    for key in [
        "OPENROUTER_MODEL",
        "OPENROUTER_BASE_URL",
        "OPENROUTER_TIMEOUT",
        "OPENROUTER_MAX_RETRIES",
        "OPENROUTER_SITE_URL",
        "OPENROUTER_SITE_NAME",
    ]:
        monkeypatch.delenv(key, raising=False)

    config = OpenRouterConfig.from_env()

    assert config.api_key == "test-key"
    assert config.model == "anthropic/claude-3.5-sonnet"  # default
    assert config.base_url == "https://openrouter.ai/api/v1"  # default
    assert config.timeout == 60.0  # default
    assert config.max_retries == 3  # default
    assert config.site_url is None
    assert config.site_name is None


def test_openrouter_config_defaults():
    """Test OpenRouterConfig default values."""
    config = OpenRouterConfig(api_key="test-key")

    assert config.model == "anthropic/claude-3.5-sonnet"
    assert config.base_url == "https://openrouter.ai/api/v1"
    assert config.timeout == 60.0
    assert config.max_retries == 3
    assert config.base_delay == 1.0
    assert config.max_delay == 60.0


def test_openrouter_config_from_toml(monkeypatch, tmp_path):
    """Test loading config from .openrouter.toml file."""
    # Create a temporary .openrouter.toml
    toml_content = """
[retry]
max_retries = 5
base_delay = 2.0
max_delay = 120.0

[connection]
timeout = 90.0
"""
    toml_file = tmp_path / ".openrouter.toml"
    toml_file.write_text(toml_content)

    # Change to temp directory so it finds our config
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    config = OpenRouterConfig.from_env()

    # Values from TOML
    assert config.timeout == 90.0
    assert config.max_retries == 5
    assert config.base_delay == 2.0
    assert config.max_delay == 120.0

    # Defaults for other fields
    assert config.model == "anthropic/claude-3.5-sonnet"
    assert config.base_url == "https://openrouter.ai/api/v1"


def test_openrouter_config_env_overrides_toml(monkeypatch, tmp_path):
    """Test that environment variables override TOML config."""
    toml_content = """
[retry]
max_retries = 5

[connection]
timeout = 90.0
"""
    toml_file = tmp_path / ".openrouter.toml"
    toml_file.write_text(toml_content)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("OPENROUTER_TIMEOUT", "120.0")  # Override TOML
    monkeypatch.setenv("OPENROUTER_MAX_RETRIES", "7")  # Override TOML

    config = OpenRouterConfig.from_env()

    # Env vars win
    assert config.timeout == 120.0
    assert config.max_retries == 7

    # TOML value for fields not in env
    assert config.base_delay == 1.0  # default (not in TOML)


# ==============================================================================
# Client Tests
# ==============================================================================


def test_client_initialization():
    """Test client initialization with config."""
    config = OpenRouterConfig(api_key="test-key", model="test/model")
    client = RequestsOpenRouterClient(config)

    assert client.config == config
    assert client.model_name == "test/model"
    assert isinstance(client.session, requests.Session)


def test_client_initialization_with_custom_session():
    """Test client can use custom session."""
    config = OpenRouterConfig(api_key="test-key")
    custom_session = Mock(spec=requests.Session)

    client = RequestsOpenRouterClient(config, session=custom_session)

    assert client.session is custom_session


def test_client_complete_success():
    """Test successful API call."""
    config = OpenRouterConfig(api_key="test-key", model="test/model")
    mock_session = Mock(spec=requests.Session)

    # Mock successful response
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "Generated response"}}],
        "usage": {"total_tokens": 150},
    }
    mock_session.post.return_value = mock_response

    client = RequestsOpenRouterClient(config, session=mock_session)
    text, tokens = client.complete(
        system_prompt="You are helpful",
        user_prompt="Say hello",
        max_tokens=100,
        temperature=0.7,
    )

    assert text == "Generated response"
    assert tokens == 150

    # Verify request
    mock_session.post.assert_called_once()
    call_args = mock_session.post.call_args
    assert call_args[0][0] == "https://openrouter.ai/api/v1/chat/completions"
    assert call_args[1]["json"]["model"] == "test/model"
    assert call_args[1]["json"]["max_tokens"] == 100
    assert call_args[1]["json"]["temperature"] == 0.7
    assert call_args[1]["headers"]["Authorization"] == "Bearer test-key"


def test_client_complete_with_site_metadata():
    """Test that site metadata is sent in headers."""
    config = OpenRouterConfig(
        api_key="test-key",
        site_url="https://mysite.com",
        site_name="MyApp",
    )
    mock_session = Mock(spec=requests.Session)
    mock_response = Mock()
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "Response"}}],
        "usage": {"total_tokens": 50},
    }
    mock_session.post.return_value = mock_response

    client = RequestsOpenRouterClient(config, session=mock_session)
    client.complete("system", "user")

    headers = mock_session.post.call_args[1]["headers"]
    assert headers["Referer"] == "https://mysite.com"
    assert headers["X-Title"] == "MyApp"


def test_client_complete_list_based_content():
    """Test handling of list-based message content from providers."""
    config = OpenRouterConfig(api_key="test-key")
    mock_session = Mock(spec=requests.Session)
    mock_response = Mock()

    # Some providers return content as list of segments
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": [
                        {"text": "Hello "},
                        {"text": "world"},
                        {"text": "!"},
                    ]
                }
            }
        ],
        "usage": {"total_tokens": 10},
    }
    mock_session.post.return_value = mock_response

    client = RequestsOpenRouterClient(config, session=mock_session)
    text, tokens = client.complete("system", "user")

    # Should concatenate segments
    assert text == "Hello world!"
    assert tokens == 10


def test_client_complete_mixed_list_content():
    """Test handling of mixed content types in list."""
    config = OpenRouterConfig(api_key="test-key")
    mock_session = Mock(spec=requests.Session)
    mock_response = Mock()

    # Mixed dict and string segments
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": [
                        {"text": "Start "},
                        "middle ",  # Plain string
                        {"text": "end"},
                    ]
                }
            }
        ],
        "usage": {"total_tokens": 5},
    }
    mock_session.post.return_value = mock_response

    client = RequestsOpenRouterClient(config, session=mock_session)
    text, tokens = client.complete("system", "user")

    assert text == "Start middle end"


def test_client_complete_http_error_retryable():
    """Test retry on 429 rate limit."""
    config = OpenRouterConfig(api_key="test-key", max_retries=3, base_delay=0.01)
    mock_session = Mock(spec=requests.Session)

    # First call: 429 error, second call: success
    error_response = Mock()
    error_response.status_code = 429
    error_response.text = "Rate limited"
    error_response.raise_for_status.side_effect = requests.HTTPError(
        response=error_response
    )

    success_response = Mock()
    success_response.json.return_value = {
        "choices": [{"message": {"content": "Success after retry"}}],
        "usage": {"total_tokens": 100},
    }

    mock_session.post.side_effect = [error_response, success_response]

    client = RequestsOpenRouterClient(config, session=mock_session)

    with patch("time.sleep"):  # Don't actually sleep in tests
        text, tokens = client.complete("system", "user")

    assert text == "Success after retry"
    assert tokens == 100
    assert mock_session.post.call_count == 2


def test_client_complete_http_error_non_retryable():
    """Test non-retryable HTTP error (400 bad request)."""
    config = OpenRouterConfig(api_key="test-key", max_retries=3)
    mock_session = Mock(spec=requests.Session)

    error_response = Mock()
    error_response.status_code = 400
    error_response.text = "Bad request - invalid model"
    error_response.raise_for_status.side_effect = requests.HTTPError(
        response=error_response
    )

    mock_session.post.return_value = error_response

    client = RequestsOpenRouterClient(config, session=mock_session)

    with pytest.raises(OpenRouterError, match="HTTP 400"):
        client.complete("system", "user")

    # Should not retry on 400
    assert mock_session.post.call_count == 1


def test_client_complete_all_retries_fail():
    """Test all retries exhausted."""
    config = OpenRouterConfig(api_key="test-key", max_retries=3, base_delay=0.01)
    mock_session = Mock(spec=requests.Session)

    # All attempts fail with 500
    error_response = Mock()
    error_response.status_code = 500
    error_response.text = "Internal server error"
    error_response.raise_for_status.side_effect = requests.HTTPError(
        response=error_response
    )

    mock_session.post.return_value = error_response

    client = RequestsOpenRouterClient(config, session=mock_session)

    with patch("time.sleep"):
        with pytest.raises(OpenRouterError, match="HTTP 500"):
            client.complete("system", "user")

    # Should have tried max_retries times
    assert mock_session.post.call_count == 3


def test_client_complete_network_error_with_retry():
    """Test network error triggers retry."""
    config = OpenRouterConfig(api_key="test-key", max_retries=2, base_delay=0.01)
    mock_session = Mock(spec=requests.Session)

    # First call: network error, second call: success
    mock_session.post.side_effect = [
        requests.ConnectionError("Network failure"),
        Mock(
            json=lambda: {
                "choices": [{"message": {"content": "Success"}}],
                "usage": {"total_tokens": 50},
            }
        ),
    ]

    client = RequestsOpenRouterClient(config, session=mock_session)

    with patch("time.sleep"):
        text, tokens = client.complete("system", "user")

    assert text == "Success"
    assert mock_session.post.call_count == 2


def test_client_complete_invalid_response_structure():
    """Test error on invalid response structure."""
    config = OpenRouterConfig(api_key="test-key")
    mock_session = Mock(spec=requests.Session)

    # Response missing 'choices'
    mock_response = Mock()
    mock_response.json.return_value = {"usage": {"total_tokens": 50}}
    mock_session.post.return_value = mock_response

    client = RequestsOpenRouterClient(config, session=mock_session)

    with pytest.raises(OpenRouterError, match="no choices"):
        client.complete("system", "user")


def test_client_complete_missing_message_content():
    """Test error when choice is missing message content."""
    config = OpenRouterConfig(api_key="test-key")
    mock_session = Mock(spec=requests.Session)

    mock_response = Mock()
    mock_response.json.return_value = {
        "choices": [{"no_message_key": "wrong structure"}],
        "usage": {"total_tokens": 50},
    }
    mock_session.post.return_value = mock_response

    client = RequestsOpenRouterClient(config, session=mock_session)

    with pytest.raises(OpenRouterError, match="Invalid choice structure"):
        client.complete("system", "user")


def test_client_complete_zero_tokens_when_usage_missing():
    """Test token count defaults to 0 when usage not in response."""
    config = OpenRouterConfig(api_key="test-key")
    mock_session = Mock(spec=requests.Session)

    mock_response = Mock()
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "Response"}}],
        # No 'usage' field
    }
    mock_session.post.return_value = mock_response

    client = RequestsOpenRouterClient(config, session=mock_session)
    text, tokens = client.complete("system", "user")

    assert text == "Response"
    assert tokens == 0


# ==============================================================================
# Retry Timing Tests
# ==============================================================================


def test_exponential_backoff_timing():
    """Test exponential backoff delays."""
    config = OpenRouterConfig(
        api_key="test-key",
        max_retries=4,
        base_delay=1.0,
        max_delay=10.0,
    )
    mock_session = Mock(spec=requests.Session)

    error_response = Mock()
    error_response.status_code = 503
    error_response.text = "Service unavailable"
    error_response.raise_for_status.side_effect = requests.HTTPError(
        response=error_response
    )
    mock_session.post.return_value = error_response

    client = RequestsOpenRouterClient(config, session=mock_session)

    sleep_calls = []

    def mock_sleep(duration):
        sleep_calls.append(duration)

    with patch("time.sleep", side_effect=mock_sleep):
        with pytest.raises(OpenRouterError):
            client.complete("system", "user")

    # Expected delays: 1s (2^0), 2s (2^1), 4s (2^2), 8s (2^3)
    # But we max out at 3 retries, so only 3 sleeps
    assert len(sleep_calls) == 3
    assert sleep_calls[0] == 1.0  # 2^0 * 1.0
    assert sleep_calls[1] == 2.0  # 2^1 * 1.0
    assert sleep_calls[2] == 4.0  # 2^2 * 1.0


def test_exponential_backoff_capped_at_max_delay():
    """Test that backoff doesn't exceed max_delay."""
    config = OpenRouterConfig(
        api_key="test-key",
        max_retries=6,
        base_delay=1.0,
        max_delay=5.0,  # Cap at 5 seconds
    )
    mock_session = Mock(spec=requests.Session)

    error_response = Mock()
    error_response.status_code = 503
    error_response.text = "Service unavailable"
    error_response.raise_for_status.side_effect = requests.HTTPError(
        response=error_response
    )
    mock_session.post.return_value = error_response

    client = RequestsOpenRouterClient(config, session=mock_session)

    sleep_calls = []

    def mock_sleep(duration):
        sleep_calls.append(duration)

    with patch("time.sleep", side_effect=mock_sleep):
        with pytest.raises(OpenRouterError):
            client.complete("system", "user")

    # Delays: 1, 2, 4, 5(capped), 5(capped)
    assert all(delay <= 5.0 for delay in sleep_calls)
    assert sleep_calls[-1] == 5.0  # Last delays should be capped


# ==============================================================================
# Factory Tests
# ==============================================================================


def test_get_client_returns_singleton(monkeypatch):
    """Test that get_client() returns same instance on repeated calls."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    # Reset to ensure clean state
    reset_client()

    client1 = get_client()
    client2 = get_client()

    assert client1 is client2


def test_get_client_with_custom_config_bypasses_cache(monkeypatch):
    """Test that passing config creates new instance."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    reset_client()

    # Get default client
    default_client = get_client()

    # Get client with custom config
    custom_config = OpenRouterConfig(api_key="custom-key", model="custom/model")
    custom_client = get_client(config=custom_config)

    assert custom_client is not default_client
    assert custom_client.model_name == "custom/model"
    assert default_client.model_name != "custom/model"


def test_get_client_creates_from_env(monkeypatch):
    """Test that get_client() loads config from environment."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "env-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "env/model")

    reset_client()

    client = get_client()

    assert client.model_name == "env/model"


def test_reset_client_clears_cache(monkeypatch):
    """Test that reset_client() forces new instance creation."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    reset_client()

    client1 = get_client()
    reset_client()
    client2 = get_client()

    assert client1 is not client2


def test_get_client_missing_api_key_raises_error(monkeypatch):
    """Test that get_client() raises error when API key not set."""
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    reset_client()

    with pytest.raises(OpenRouterError, match="OPENROUTER_API_KEY"):
        get_client()


# ==============================================================================
# Protocol Compliance Tests
# ==============================================================================


def test_client_satisfies_protocol():
    """Test that RequestsOpenRouterClient satisfies LLMProvider protocol."""
    config = OpenRouterConfig(api_key="test-key")
    client = RequestsOpenRouterClient(config)

    # Check protocol attributes/methods exist
    assert hasattr(client, "model_name")
    assert hasattr(client, "complete")
    assert callable(client.complete)

    # Type checker should accept this (runtime check only)
    provider: LLMProvider = client
    assert provider.model_name == "anthropic/claude-3.5-sonnet"
