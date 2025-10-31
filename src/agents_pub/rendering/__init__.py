"""
HTML/Markdown rendering and template management.

This module provides utilities for rendering content to HTML and managing
Jinja2 templates for GitHub Pages publication.

Planned functionality:
- Jinja2 template rendering
- HTML page generation from summaries
- Tabbed interface for persona summaries
- Video embedding
- Markdown to HTML conversion
- Search index generation
- Asset pipeline (CSS, JS, images)

TODO:
- Implement TemplateRenderer for Jinja2 templates
- Add PageBuilder for constructing HTML pages
- Create default templates (transcript.html, index.html, browse.html)
- Implement TabRenderer for persona summary tabs
- Add VideoEmbedder for YouTube/Vimeo embedding
- Implement SearchIndexBuilder
- Add AssetCopier for CSS/JS/images
- Implement ClipboardHelper for copy-to-clipboard functionality
- Add responsive design utilities

Templates will include:
- docs/templates/base.html - Base layout
- docs/templates/transcript.html - Individual transcript page
- docs/templates/index.html - Landing page with search
- docs/templates/browse.html - Browse all transcripts
- docs/css/style.css - Main stylesheet
- docs/js/search.js - Search functionality
- docs/js/clipboard.js - Copy-to-clipboard
- docs/js/tabs.js - Tab switching for personas
"""

# Future exports will be added here as implementation progresses
__all__ = []
