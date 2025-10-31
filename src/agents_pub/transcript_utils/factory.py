"""
Adapter factory for transcript processing.

This module provides automatic adapter selection based on transcript format.
"""

from typing import Any, Dict, List

from .base_adapter import TranscriptAdapter
from .youtube_adapter import YouTubeTranscriptAdapter


# Registry of available adapters (priority order)
ADAPTERS: List[TranscriptAdapter] = [
    YouTubeTranscriptAdapter(),
]


def get_adapter(transcript: Dict[str, Any]) -> TranscriptAdapter:
    """
    Find the first adapter that can handle the given transcript.

    Adapters are tried in registration order. The first adapter whose
    can_handle() method returns True is selected.

    Args:
        transcript: Dictionary containing transcript data

    Returns:
        An adapter instance capable of handling the transcript

    Raises:
        ValueError: If no suitable adapter is found

    Example:
        >>> transcript = {"extracted_paragraphs": [...], "metadata": {...}}
        >>> adapter = get_adapter(transcript)
        >>> text = adapter.to_llm_string(transcript)
    """
    for adapter in ADAPTERS:
        if adapter.can_handle(transcript):
            return adapter

    raise ValueError(
        "No suitable transcript adapter found. "
        "Supported formats: YouTube (extracted_paragraphs)"
    )
