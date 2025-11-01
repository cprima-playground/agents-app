"""
HTML/Markdown rendering and template management.

This module provides utilities for rendering content to HTML and managing
Jinja2 templates for static site generation.

Features:
- Jinja2 template rendering with Markdown conversion
- HTML page generation from summaries with theme support
- Tabbed interface for persona summaries
- Copy-to-clipboard functionality
- Theme switcher (Solarized Light, Solarized Dark, DHL)
- Responsive design with CSS custom properties
"""

from .base import BaseRenderer, RendererConfig
from .html_renderer import HTMLRenderer, build_html_page, load_transcript_metadata
from .utils import markdown_to_html, slugify, format_duration

__all__ = [
    'BaseRenderer',
    'RendererConfig',
    'HTMLRenderer',
    'build_html_page',
    'load_transcript_metadata',
    'markdown_to_html',
    'slugify',
    'format_duration',
]
