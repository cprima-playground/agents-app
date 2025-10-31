"""agents-pub: Local utilities for the agents-pub repository."""

from .transcript_utils import (
    build_llm_input,
    build_llm_input_from_transcript,
    get_adapter,
    TranscriptAdapter,
    YouTubeTranscriptAdapter,
)

__all__ = [
    # Primary API
    "build_llm_input",
    # Legacy API (backward compatibility)
    "build_llm_input_from_transcript",
    # Advanced usage
    "get_adapter",
    "TranscriptAdapter",
    "YouTubeTranscriptAdapter",
]
