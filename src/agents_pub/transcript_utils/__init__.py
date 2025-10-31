"""
Transcript utilities for agents-pub.

This package provides adapters to convert various transcript formats
into LLM-ready strings, isolating ingestion quirks from summarization code.

Public API:
    build_llm_input() - Recommended: Auto-detect format and convert
    build_llm_input_from_transcript() - Deprecated: Legacy name (YouTube-specific)

Advanced usage:
    TranscriptAdapter - Base class for custom adapters
    YouTubeTranscriptAdapter - YouTube format handler
    get_adapter() - Manual adapter selection
"""

from typing import Any, Dict

from .base_adapter import TranscriptAdapter
from .factory import (
    get_adapter,
    register_adapter,
    list_adapters,
    clear_adapters,
)
from .youtube_adapter import YouTubeTranscriptAdapter

__all__ = [
    # Primary API
    "build_llm_input",
    # Legacy API (backward compatibility)
    "build_llm_input_from_transcript",
    # Advanced usage
    "TranscriptAdapter",
    "YouTubeTranscriptAdapter",
    "get_adapter",
    "register_adapter",
    "list_adapters",
    "clear_adapters",
]


def build_llm_input(
    transcript: Dict[str, Any],
    *,
    include_metadata: bool = True,
    line_separator: str = "\n",
    compact: bool = False
) -> str:
    """
    Convert transcript JSON to LLM-ready string (auto-detect format).

    This function automatically selects the appropriate adapter based on the
    transcript structure and converts it to a clean, LLM-ready string.

    Args:
        transcript: Dictionary containing transcript data
        include_metadata: Whether to include metadata header
        line_separator: String to join lines (default: newline)
        compact: If True, join paragraphs with spaces instead of newlines

    Returns:
        Formatted string ready for LLM consumption

    Raises:
        ValueError: If no adapter can handle the transcript or content is invalid

    Example:
        >>> transcript = load_transcript("video.json")
        >>> llm_text = build_llm_input(transcript)
        >>> response = llm.complete(llm_text)
    """
    adapter = get_adapter(transcript)
    return adapter.to_llm_string(
        transcript,
        include_metadata=include_metadata,
        line_separator=line_separator,
        compact=compact
    )


def build_llm_input_from_transcript(
    transcript: Dict[str, Any],
    *,
    include_metadata: bool = True,
    line_separator: str = "\n",
    compact: bool = False
) -> str:
    """
    Convert transcript JSON to LLM-ready string.

    .. deprecated:: 0.1.0
        Use :func:`build_llm_input` instead. This function is kept for
        backward compatibility but will be removed in a future version.

    This function is now an alias for build_llm_input() and uses the
    same auto-detection mechanism.

    Args:
        transcript: Dictionary containing transcript data
        include_metadata: Whether to include metadata header
        line_separator: String to join lines (default: newline)
        compact: If True, join paragraphs with spaces instead of newlines

    Returns:
        Formatted string ready for LLM consumption

    Raises:
        ValueError: If no adapter can handle the transcript or content is invalid
    """
    return build_llm_input(
        transcript,
        include_metadata=include_metadata,
        line_separator=line_separator,
        compact=compact
    )
