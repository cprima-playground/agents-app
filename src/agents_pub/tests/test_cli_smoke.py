"""
CLI smoke tests.

These tests verify that the CLI loads correctly, shows help, and exposes
all placeholder commands without executing them.

Tests DO NOT:
- Call OpenRouter API
- Write to filesystem
- Execute actual command logic

Tests DO:
- Import CLI modules
- Invoke CLI with --help
- Verify command structure
- Check that commands raise NotImplementedError when called
"""

import pytest
from typer.testing import CliRunner

from ..cli import app

runner = CliRunner()


# ============================================================================
# Basic CLI Tests
# ============================================================================

def test_cli_imports():
    """Test that CLI modules import without errors."""
    from ..cli import app
    from ..cli.commands import summarize, build, publish, serve
    from ..cli.commands import config as config_cmd

    # Should import successfully
    assert app is not None
    assert summarize.app is not None
    assert build.app is not None
    assert publish.app is not None
    assert serve.app is not None
    assert config_cmd.app is not None


def test_cli_help():
    """Test that --help works."""
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "agents-pub" in result.stdout
    assert "Generate and publish persona-based content summaries" in result.stdout


def test_cli_version():
    """Test that --version works."""
    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert "version" in result.stdout.lower()


# ============================================================================
# Command Discovery Tests
# ============================================================================

def test_all_commands_discoverable():
    """Test that all commands are registered and show in help."""
    result = runner.invoke(app, ["--help"])

    # All main commands should be listed
    assert "summarize" in result.stdout
    assert "build" in result.stdout
    assert "publish" in result.stdout
    assert "serve" in result.stdout
    assert "config" in result.stdout


# ============================================================================
# Command Help Tests
# ============================================================================

def test_summarize_help():
    """Test summarize command help."""
    result = runner.invoke(app, ["summarize", "--help"])

    assert result.exit_code == 0
    assert "summarize" in result.stdout.lower()
    assert "persona" in result.stdout.lower()


def test_build_help():
    """Test build command help."""
    result = runner.invoke(app, ["build", "--help"])

    assert result.exit_code == 0
    assert "build" in result.stdout.lower()
    assert "html" in result.stdout.lower() or "page" in result.stdout.lower()


def test_publish_help():
    """Test publish command help."""
    result = runner.invoke(app, ["publish", "--help"])

    assert result.exit_code == 0
    assert "publish" in result.stdout.lower()
    assert "workflow" in result.stdout.lower()


def test_serve_help():
    """Test serve command help."""
    result = runner.invoke(app, ["serve", "--help"])

    assert result.exit_code == 0
    assert "serve" in result.stdout.lower()
    assert "server" in result.stdout.lower() or "preview" in result.stdout.lower()


def test_config_help():
    """Test config command help."""
    result = runner.invoke(app, ["config", "--help"])

    assert result.exit_code == 0
    assert "config" in result.stdout.lower()


# ============================================================================
# NotImplementedError Tests
# ============================================================================

def test_summarize_generate_raises_not_implemented(tmp_path):
    """Test that summarize generate command raises NotImplementedError."""
    # Create dummy transcript file
    transcript_file = tmp_path / "transcript.json"
    transcript_file.write_text("{}")

    result = runner.invoke(app, ["summarize", "generate", str(transcript_file)])

    # Should exit with error
    assert result.exit_code != 0
    assert "coming soon" in result.stdout.lower()


def test_build_pages_raises_not_implemented(tmp_path):
    """Test that build pages command raises NotImplementedError."""
    # Create dummy summary file
    summary_file = tmp_path / "summaries.json"
    summary_file.write_text("{}")

    result = runner.invoke(app, ["build", "pages", str(summary_file)])

    # Should exit with error
    assert result.exit_code != 0
    assert "coming soon" in result.stdout.lower()


def test_publish_workflow_raises_not_implemented():
    """Test that publish workflow command raises NotImplementedError."""
    result = runner.invoke(app, ["publish", "workflow", "https://example.com/video"])

    # Should exit with error
    assert result.exit_code != 0
    assert "coming soon" in result.stdout.lower()


def test_serve_start_raises_not_implemented():
    """Test that serve start command raises NotImplementedError."""
    result = runner.invoke(app, ["serve", "start"])

    # Should exit with error
    assert result.exit_code != 0
    assert "coming soon" in result.stdout.lower()


def test_config_validate_raises_not_implemented():
    """Test that config validate command raises NotImplementedError."""
    result = runner.invoke(app, ["config", "validate"])

    # Should exit with error
    assert result.exit_code != 0
    assert "coming soon" in result.stdout.lower()


# ============================================================================
# Global Options Tests
# ============================================================================

def test_verbose_option():
    """Test that --verbose option is accepted."""
    result = runner.invoke(app, ["--verbose", "--help"])

    # Should not error
    assert result.exit_code == 0


def test_config_option(tmp_path):
    """Test that --config option is accepted."""
    # Create a dummy config file
    config_file = tmp_path / "config.json"
    config_file.write_text("{}")

    result = runner.invoke(app, ["--config", str(config_file), "--help"])

    # Should not error with existing file
    assert result.exit_code == 0


def test_output_dir_option():
    """Test that --output-dir option is accepted."""
    result = runner.invoke(app, ["--output-dir", "/tmp", "--help"])

    # Should not error
    assert result.exit_code == 0


# ============================================================================
# Module Skeleton Tests
# ============================================================================

def test_module_skeletons_import():
    """Test that module skeletons import successfully."""
    from ..transcripts import __all__ as transcripts_all
    from ..llm import __all__ as llm_all
    from ..rendering import __all__ as rendering_all

    # Should be empty (no implementations yet)
    assert transcripts_all == []
    assert llm_all == []
    assert rendering_all == []
