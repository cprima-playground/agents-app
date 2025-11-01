import os
from pathlib import Path


def pytest_addoption(parser):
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

        # Look for .env in project root
        project_root = Path(__file__).parent
        env_file = project_root / ".env"

        if env_file.exists():
            load_dotenv(env_file)
            # Print without unicode chars for Windows compatibility
            print(f"\nLoaded environment from {env_file}")

        # Support separate test API key
        test_key = os.getenv("OPENROUTER_TEST_API_KEY")
        if test_key:
            os.environ["OPENROUTER_API_KEY"] = test_key
            print("Using OPENROUTER_TEST_API_KEY for tests")

    except ImportError:
        # python-dotenv not available, rely on existing environment
        pass

