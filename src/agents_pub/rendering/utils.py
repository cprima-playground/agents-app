"""
Utility functions for rendering.

Provides helpers for:
- Markdown to HTML conversion
- Slug generation
- Asset management
- Path manipulation
"""

import hashlib
import re
import shutil
from pathlib import Path
from typing import Optional

import markdown
from markdown.extensions import fenced_code, tables, codehilite


def markdown_to_html(text: str, enable_code_highlighting: bool = True) -> str:
    """
    Convert Markdown text to HTML.

    Args:
        text: Markdown source text
        enable_code_highlighting: Enable syntax highlighting for code blocks

    Returns:
        HTML string
    """
    extensions = [
        'fenced_code',  # ```python style code blocks
        'tables',       # GitHub-style tables
        'nl2br',        # Convert newlines to <br>
    ]

    if enable_code_highlighting:
        extensions.append('codehilite')

    md = markdown.Markdown(extensions=extensions)
    return md.convert(text)


def slugify(text: str) -> str:
    """
    Convert text to URL-safe slug.

    Args:
        text: Text to slugify

    Returns:
        Lowercase slug with hyphens

    Example:
        >>> slugify("MCP and Java Apps: Building a Client")
        'mcp-and-java-apps-building-a-client'
    """
    # Convert to lowercase
    text = text.lower()

    # Remove special characters, keep alphanumeric and spaces
    text = re.sub(r'[^a-z0-9\s-]', '', text)

    # Replace spaces and multiple hyphens with single hyphen
    text = re.sub(r'[\s-]+', '-', text)

    # Strip leading/trailing hyphens
    text = text.strip('-')

    return text


def generate_content_hash(content: str) -> str:
    """
    Generate short hash for content (for cache busting).

    Args:
        content: Content to hash

    Returns:
        First 8 characters of SHA256 hash
    """
    return hashlib.sha256(content.encode()).hexdigest()[:8]


def copy_file_with_hash(
    source: Path,
    dest_dir: Path,
    hash_suffix: bool = False
) -> Path:
    """
    Copy file to destination, optionally with hash suffix for cache busting.

    Args:
        source: Source file path
        dest_dir: Destination directory
        hash_suffix: Add content hash to filename

    Returns:
        Path to copied file

    Example:
        style.css -> style-a1b2c3d4.css
    """
    dest_dir.mkdir(parents=True, exist_ok=True)

    if hash_suffix:
        content_hash = generate_content_hash(source.read_text())
        stem = source.stem
        suffix = source.suffix
        dest_name = f"{stem}-{content_hash}{suffix}"
    else:
        dest_name = source.name

    dest = dest_dir / dest_name
    shutil.copy2(source, dest)
    return dest


def copy_directory_tree(source_dir: Path, dest_dir: Path) -> None:
    """
    Recursively copy directory tree.

    Args:
        source_dir: Source directory
        dest_dir: Destination directory
    """
    dest_dir.mkdir(parents=True, exist_ok=True)

    for item in source_dir.rglob('*'):
        if item.is_file():
            relative = item.relative_to(source_dir)
            dest = dest_dir / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, dest)


def format_duration(seconds: Optional[int]) -> str:
    """
    Format duration in seconds to human-readable string.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted string like "1h 23m" or "45m" or "2m 15s"

    Example:
        >>> format_duration(4920)
        '1h 22m'
        >>> format_duration(185)
        '3m 5s'
    """
    if seconds is None:
        return "Unknown"

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        return f"{hours}h {minutes}m"
    elif minutes > 0:
        if secs > 0:
            return f"{minutes}m {secs}s"
        return f"{minutes}m"
    else:
        return f"{secs}s"


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for filesystem safety.

    Args:
        filename: Original filename

    Returns:
        Safe filename

    Example:
        >>> sanitize_filename("My File: Test.txt")
        'My_File_Test.txt'
    """
    # Replace unsafe characters with underscore
    safe = re.sub(r'[<>:"/\\|?*]', '_', filename)

    # Remove control characters
    safe = re.sub(r'[\x00-\x1f\x7f]', '', safe)

    # Collapse multiple underscores
    safe = re.sub(r'_+', '_', safe)

    return safe
