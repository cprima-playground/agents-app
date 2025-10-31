"""
Adapter factory for transcript processing.

This module provides automatic adapter selection based on transcript format,
with support for custom adapter registration.
"""

from typing import Any, Dict, List

from .base_adapter import TranscriptAdapter
from .youtube_adapter import YouTubeTranscriptAdapter


# Registry of available adapters (priority order)
# Note: First matching adapter is used, so order matters
_ADAPTERS: List[TranscriptAdapter] = [
    YouTubeTranscriptAdapter(),
]


def register_adapter(adapter: TranscriptAdapter, priority: int = -1) -> None:
    """
    Register a custom transcript adapter.

    Adapters are tried in registration order. Use priority to control placement:
    - priority >= 0: Insert at that index (0 = highest priority)
    - priority < 0: Append to end (default, lowest priority)

    Args:
        adapter: TranscriptAdapter instance to register
        priority: Position in adapter list (0 = first, -1 = last)

    Example:
        >>> from agents_pub.transcript_utils import register_adapter
        >>> from my_module import CustomAdapter
        >>> register_adapter(CustomAdapter(), priority=0)  # Try first
    """
    if priority < 0:
        _ADAPTERS.append(adapter)
    else:
        _ADAPTERS.insert(priority, adapter)


def list_adapters() -> List[TranscriptAdapter]:
    """
    Get list of registered adapters.

    Returns:
        List of registered adapter instances
    """
    return _ADAPTERS.copy()


def clear_adapters() -> None:
    """
    Clear all registered adapters.

    Useful for testing or when you want to register a completely custom set.
    """
    _ADAPTERS.clear()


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
    for adapter in _ADAPTERS:
        if adapter.can_handle(transcript):
            return adapter

    # Build helpful error message with registered adapter types
    adapter_types = [type(a).__name__ for a in _ADAPTERS]
    raise ValueError(
        f"No suitable transcript adapter found. "
        f"Registered adapters: {', '.join(adapter_types)}"
    )
