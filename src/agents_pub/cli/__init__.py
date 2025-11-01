"""
Command-line interface for agents-pub.

This CLI provides commands for generating persona-based summaries and
building HTML pages from video transcripts.

Usage:
    agents-pub --help
    agents-pub summarize <transcript-file>
    agents-pub build <summary-file>
    agents-pub config validate
"""

import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.logging import RichHandler

# Set UTF-8 encoding for Windows console
import sys
import os
if sys.platform == "win32":
    # Force UTF-8 encoding to support Rich Unicode characters
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    # Set environment variable for subprocesses
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# Load .env file if available
try:
    from dotenv import load_dotenv
    # Look for .env in current directory or parent directories
    load_dotenv(dotenv_path=Path.cwd() / ".env", verbose=False)
except ImportError:
    # python-dotenv not installed, rely on existing environment
    pass

# Import command modules
from .commands import summarize, build, config as config_cmd, publish

# Create main Typer app
app = typer.Typer(
    name="agents-pub",
    help="Generate persona-based summaries and build HTML pages from video transcripts.",
    add_completion=False,
    rich_markup_mode="rich",
)

# Global console for rich output
console = Console()

# Global state for verbose mode
class State:
    """Global CLI state."""
    verbose: bool = False
    config_path: Optional[Path] = None
    output_dir: Optional[Path] = None


state = State()


def version_callback(value: bool):
    """Show version and exit."""
    if value:
        try:
            from .. import __version__
            version = __version__
        except (ImportError, AttributeError):
            version = "0.0.0"
        console.print(f"agents-pub version {version}")
        raise typer.Exit()


def configure_logging(verbose: bool = False):
    """Configure logging with Rich handler."""
    level = logging.DEBUG if verbose else logging.INFO

    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )


@app.callback()
def main(
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Enable verbose logging",
    ),
    config: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to configuration file",
        exists=True,
    ),
    output_dir: Optional[Path] = typer.Option(
        None,
        "--output-dir",
        "-o",
        help="Override default output directory",
    ),
    version: bool = typer.Option(
        False,
        "--version",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit",
    ),
):
    """
    agents-pub: Generate persona-based content summaries.

    This tool generates persona-specific summaries from video transcripts
    using LLMs and builds publication-ready HTML pages.
    """
    # Update global state
    state.verbose = verbose
    state.config_path = config
    state.output_dir = output_dir

    # Configure logging
    configure_logging(verbose)


# Register commands
app.add_typer(summarize.app, name="summarize")
app.add_typer(build.app, name="build")
app.add_typer(config_cmd.app, name="config")
app.add_typer(publish.app, name="publish")


if __name__ == "__main__":
    app()
