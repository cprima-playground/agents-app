"""Pytest configuration for agents_pub tests.

This conftest.py provides:
- Custom pytest options (--run-openrouter-smoke)
- Automatic .env file loading
- Support for separate test API keys
"""

import os
from pathlib import Path


def pytest_addoption(parser):
    """Add custom command-line options."""
    parser.addoption(
        "--run-openrouter-smoke",
        action="store_true",
        default=False,
        help="run live OpenRouter smoke test",
    )


def pytest_configure(config):
    """Load .env file before running tests."""
    try:
        from dotenv import load_dotenv

        # Look for .env in project root (3 levels up: tests -> agents_pub -> src -> root)
        project_root = Path(__file__).parent.parent.parent.parent
        env_file = project_root / ".env"

        if env_file.exists():
            load_dotenv(env_file)
            print(f"\nLoaded environment from {env_file}")

        # Support separate test API key
        test_key = os.getenv("OPENROUTER_TEST_API_KEY")
        if test_key:
            os.environ["OPENROUTER_API_KEY"] = test_key
            print("Using OPENROUTER_TEST_API_KEY for tests")

    except ImportError:
        # python-dotenv not available, rely on existing environment
        pass
