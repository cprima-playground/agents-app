"""
Base renderer protocol for extensible output formats.

This module defines the protocol for rendering SummaryCollection data
to various output formats (HTML, Markdown, email, etc.).
"""

from pathlib import Path
from typing import Dict, Any, Optional, Protocol

from ..personas.models import SummaryCollection


class BaseRenderer(Protocol):
    """
    Protocol for rendering SummaryCollection to various formats.

    Implementations must provide:
    - render_page(): Render a single collection to output format
    - render_index(): Render an index/landing page (optional)
    - get_file_extension(): Return appropriate file extension

    This protocol-based design allows for:
    - HTML rendering (Jinja2 templates)
    - Markdown rendering (for documentation)
    - Email rendering (HTML email with inline CSS)
    - Adaptive Cards (JSON for Microsoft Teams)
    - Pandoc rendering (for PDF/EPUB generation)
    """

    def render_page(
        self,
        collection: SummaryCollection,
        output_path: Path,
        template_context: Optional[Dict[str, Any]] = None
    ) -> Path:
        """
        Render a single SummaryCollection to the target format.

        Args:
            collection: The summary collection to render
            output_path: Where to write the rendered output
            template_context: Additional context for templates

        Returns:
            Path to the rendered file
        """
        ...

    def render_index(
        self,
        collections: list[SummaryCollection],
        output_path: Path,
        template_context: Optional[Dict[str, Any]] = None
    ) -> Path:
        """
        Render an index/landing page for multiple collections.

        Args:
            collections: List of collections to include in index
            output_path: Where to write the index file
            template_context: Additional context for templates

        Returns:
            Path to the rendered index file
        """
        ...

    def get_file_extension(self) -> str:
        """Return the file extension for this renderer (e.g., 'html', 'md')."""
        ...

    def copy_assets(self, output_dir: Path) -> None:
        """
        Copy static assets (CSS, JS, images) to output directory.

        Args:
            output_dir: Directory to copy assets to
        """
        ...


class RendererConfig:
    """Configuration for renderer behavior."""

    def __init__(
        self,
        template_dir: Optional[Path] = None,
        enable_themes: bool = True,
        enable_clipboard: bool = True,
        enable_search: bool = False,
        custom_css: Optional[Path] = None,
        custom_js: Optional[Path] = None,
    ):
        """
        Initialize renderer configuration.

        Args:
            template_dir: Custom template directory (None = use embedded)
            enable_themes: Enable theme switcher
            enable_clipboard: Enable copy-to-clipboard
            enable_search: Enable search functionality
            custom_css: Path to custom CSS file
            custom_js: Path to custom JavaScript file
        """
        self.template_dir = template_dir
        self.enable_themes = enable_themes
        self.enable_clipboard = enable_clipboard
        self.enable_search = enable_search
        self.custom_css = custom_css
        self.custom_js = custom_js
