"""
HTML renderer using Jinja2 templates and Markdown conversion.

This module provides HTMLRenderer that implements BaseRenderer protocol
for generating static HTML pages from persona summaries.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from jinja2 import Environment, PackageLoader, select_autoescape

from ..personas.models import SummaryCollection
from .base import BaseRenderer, RendererConfig
from .utils import markdown_to_html, slugify, copy_directory_tree


class HTMLRenderer:
    """
    Renders SummaryCollection to HTML using Jinja2 templates.

    Combines data from transcript JSON (video metadata) and summaries JSON
    (persona summaries) to generate complete HTML pages with theme support.
    """

    def __init__(self, config: Optional[RendererConfig] = None):
        """
        Initialize HTML renderer.

        Args:
            config: Renderer configuration (None = use defaults)
        """
        self.config = config or RendererConfig()

        # Setup Jinja2 environment
        if self.config.template_dir:
            # Use custom templates
            from jinja2 import FileSystemLoader
            loader = FileSystemLoader(str(self.config.template_dir))
        else:
            # Use embedded templates
            loader = PackageLoader('agents_pub', 'templates/html')

        self.env = Environment(
            loader=loader,
            autoescape=select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True,
        )

        # Add custom filters
        self.env.filters['datetimeformat'] = self._format_datetime
        self.env.filters['markdown'] = markdown_to_html

    def _format_datetime(self, value: str) -> str:
        """Format ISO datetime string for display."""
        try:
            dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M UTC')
        except (ValueError, AttributeError):
            return value

    def render_page(
        self,
        collection: SummaryCollection,
        output_path: Path,
        template_context: Optional[Dict[str, Any]] = None,
        inline_assets: bool = False
    ) -> Path:
        """
        Render a single summary collection to HTML.

        Args:
            collection: The summary collection to render
            output_path: Where to write the HTML file
            template_context: Additional context (transcript metadata, etc.)
            inline_assets: If True, inline all CSS/JS into HTML

        Returns:
            Path to the rendered HTML file
        """
        # Load template
        template = self.env.get_template('transcript.html')

        # Convert Markdown summaries to HTML
        for persona in collection.personas:
            persona.summary_html = markdown_to_html(persona.summary)

        # Build context - template_context already includes collection
        context = template_context or {'collection': collection}
        context['inline_assets'] = inline_assets

        # If inlining, load CSS and JS content
        if inline_assets:
            context['inlined_css'] = self._load_all_css()
            context['inlined_js'] = self._load_all_js()

        # Render
        html = template.render(**context)

        # Write output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding='utf-8')

        return output_path

    def _load_all_css(self) -> str:
        """Load all CSS files and combine into single string."""
        try:
            from pathlib import Path
            pkg_root = Path(__file__).parent.parent
            css_path = pkg_root / 'templates' / 'html' / 'assets' / 'css' / 'style.css'

            if css_path.exists():
                return css_path.read_text(encoding='utf-8')
            return ''
        except Exception as e:
            return f'/* Error loading CSS: {e} */'

    def _load_all_js(self) -> str:
        """Load all JS files and combine into single string."""
        try:
            from pathlib import Path
            pkg_root = Path(__file__).parent.parent
            js_dir = pkg_root / 'templates' / 'html' / 'assets' / 'js'

            js_files = ['theme-switcher.js', 'tabs.js', 'clipboard.js']
            combined = []

            for js_file in js_files:
                js_path = js_dir / js_file
                if js_path.exists():
                    combined.append(f'// {js_file}')
                    combined.append(js_path.read_text(encoding='utf-8'))
                    combined.append('')

            return '\n'.join(combined)
        except Exception as e:
            return f'// Error loading JS: {e}'

    def render_index(
        self,
        collections: list[SummaryCollection],
        output_path: Path,
        template_context: Optional[Dict[str, Any]] = None
    ) -> Path:
        """
        Render an index page for multiple collections.

        Args:
            collections: List of collections to include
            output_path: Where to write the index HTML
            template_context: Additional context

        Returns:
            Path to the rendered index file

        Note: Index template not yet implemented - returns empty page
        """
        # TODO: Implement index.html template
        output_path.write_text(
            '<!DOCTYPE html><html><head><title>Index</title></head>'
            '<body><h1>Coming soon</h1></body></html>',
            encoding='utf-8'
        )
        return output_path

    def copy_assets(self, output_dir: Path) -> None:
        """
        Copy static assets (CSS, JS) to output directory.

        Args:
            output_dir: Directory to copy assets to
        """
        # Get package template directory
        import importlib.resources

        try:
            # Python 3.9+
            if hasattr(importlib.resources, 'files'):
                template_root = importlib.resources.files('agents_pub') / 'templates' / 'html'
                assets_src = template_root / 'assets'

                # Check if assets exist
                if not assets_src.is_dir():
                    # Try alternative path for development
                    from pathlib import Path
                    pkg_root = Path(__file__).parent.parent
                    assets_src = pkg_root / 'templates' / 'html' / 'assets'

                if assets_src.is_dir():
                    copy_directory_tree(assets_src, output_dir / 'assets')
                else:
                    raise FileNotFoundError(f"Assets directory not found: {assets_src}")

            else:
                # Fallback for Python 3.7-3.8
                from pathlib import Path
                pkg_root = Path(__file__).parent.parent
                assets_src = pkg_root / 'templates' / 'html' / 'assets'

                if assets_src.is_dir():
                    copy_directory_tree(assets_src, output_dir / 'assets')
                else:
                    raise FileNotFoundError(f"Assets directory not found: {assets_src}")

        except Exception as e:
            raise RuntimeError(f"Failed to copy assets: {e}")

    def get_file_extension(self) -> str:
        """Return file extension for HTML files."""
        return 'html'


def load_transcript_metadata(transcript_path: Path) -> Dict[str, Any]:
    """
    Load video metadata from transcript JSON file.

    Args:
        transcript_path: Path to transcript JSON

    Returns:
        Dictionary with video metadata, transcript paragraphs, etc.
    """
    with open(transcript_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    metadata = data.get('metadata') or {}  # Handle None case when metadata is null in JSON

    # Format upload date
    upload_date = metadata.get('upload_date', '')
    upload_date_formatted = ''
    if upload_date and len(upload_date) == 8:
        # Format: 20251031 -> 2025-10-31
        upload_date_formatted = f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:8]}"

    # Get transcript paragraphs
    transcript_paragraphs = data.get('extracted_paragraphs', [])

    return {
        'video_title': metadata.get('title', 'Unknown'),
        'video_url': metadata.get('webpage_url', ''),
        'uploader': metadata.get('uploader', ''),
        'channel_url': metadata.get('channel_url', ''),
        'channel_follower_count': metadata.get('channel_follower_count'),
        'channel_is_verified': metadata.get('channel_is_verified', False),
        'channel_description': metadata.get('channel_description', ''),
        'duration_string': metadata.get('duration_string', ''),
        'upload_date': upload_date,
        'upload_date_formatted': upload_date_formatted,
        'view_count': metadata.get('view_count'),
        'description': metadata.get('description', ''),
        'thumbnail_url': metadata.get('thumbnail', ''),
        'transcript_paragraphs': transcript_paragraphs,
        'thumbnail_path': None,  # Will be set by caller after copying thumbnail
    }


def build_html_page(
    summaries_json: Path,
    transcript_json: Optional[Path] = None,
    output_path: Optional[Path] = None,
    renderer_config: Optional[RendererConfig] = None
) -> tuple[Path, Path]:
    """
    Build HTML pages from summaries JSON and transcript JSON.

    Generates two HTML outputs:
    - index.html: with external CSS/JS assets
    - standalone.html: with all CSS/JS inlined (portable single file)

    Args:
        summaries_json: Path to summaries.json file
        transcript_json: Path to transcript JSON (optional, for metadata)
        output_path: Where to write HTML (default: next to summaries as index.html)
        renderer_config: Custom renderer configuration

    Returns:
        Tuple of (index_path, standalone_path)

    Example:
        >>> build_html_page(
        ...     Path('workspace/transcripts/video/summaries.json'),
        ...     Path('workspace/transcripts/video/transcript.json'),
        ...     Path('docs/video/index.html')
        ... )
    """
    # Load summaries
    with open(summaries_json, 'r', encoding='utf-8') as f:
        summaries_data = json.load(f)

    collection = SummaryCollection.from_dict(summaries_data)

    # Load transcript metadata if provided
    template_context = {'collection': collection}
    if transcript_json and transcript_json.exists():
        transcript_metadata = load_transcript_metadata(transcript_json)
        template_context.update(transcript_metadata)

        # Also load metadata-{hash}.json if it exists (for channel_description and other extended metadata)
        metadata_pattern = transcript_json.parent / 'metadata-*.json'
        metadata_files = list(transcript_json.parent.glob('metadata-*.json'))
        if metadata_files:
            metadata_file = metadata_files[0]  # Use first match
            try:
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    extended_metadata = json.load(f)
                # Merge channel metadata fields from extended metadata
                if 'channel_description' in extended_metadata:
                    template_context['channel_description'] = extended_metadata['channel_description']
                if 'channel_follower_count' in extended_metadata:
                    if not template_context.get('channel_follower_count'):
                        template_context['channel_follower_count'] = extended_metadata['channel_follower_count']
                if 'channel_is_verified' in extended_metadata:
                    if not template_context.get('channel_is_verified'):
                        template_context['channel_is_verified'] = extended_metadata['channel_is_verified']
                # Also load uploader if not already set (for cases where transcript metadata is null)
                if 'uploader' in extended_metadata:
                    if not template_context.get('uploader'):
                        template_context['uploader'] = extended_metadata['uploader']
            except Exception as e:
                # Log errors loading extended metadata for debugging
                import logging
                logging.warning(f"Failed to load extended metadata from {metadata_file}: {e}")
                pass

    # Determine output path
    if output_path is None:
        output_path = summaries_json.parent / 'index.html'

    # Find and copy thumbnail if it exists
    if transcript_json:
        # Look for thumbnail-*.jpg or thumbnail-*.webp in same directory
        thumbnail_patterns = ['thumbnail-*.jpg', 'thumbnail-*.webp', 'thumbnail-*.png']
        for pattern in thumbnail_patterns:
            matches = list(transcript_json.parent.glob(pattern))
            if matches:
                thumbnail_src = matches[0]
                thumbnail_dest = output_path.parent / thumbnail_src.name

                # Copy thumbnail only if source and destination are different
                if thumbnail_src.resolve() != thumbnail_dest.resolve():
                    import shutil
                    shutil.copy2(thumbnail_src, thumbnail_dest)

                # Update context with relative path
                template_context['thumbnail_path'] = thumbnail_src.name
                break

    # Render HTML
    renderer = HTMLRenderer(renderer_config)

    # Generate index.html with external assets and local thumbnail
    index_path = renderer.render_page(
        collection,
        output_path,
        template_context,
        inline_assets=False
    )

    # Copy assets for index.html
    renderer.copy_assets(output_path.parent)

    # Generate standalone.html with inlined assets and YouTube thumbnail URL
    # Use external YouTube thumbnail for portability
    standalone_context = template_context.copy()
    if 'thumbnail_url' in standalone_context and standalone_context['thumbnail_url']:
        standalone_context['thumbnail_path'] = standalone_context['thumbnail_url']

    standalone_path = output_path.parent / 'standalone.html'
    standalone_path = renderer.render_page(
        collection,
        standalone_path,
        standalone_context,
        inline_assets=True
    )

    return index_path, standalone_path
