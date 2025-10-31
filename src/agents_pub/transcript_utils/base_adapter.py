"""
Base adapter interface for transcript processing.

This module defines the abstract interface that all transcript adapters must implement,
enabling support for multiple transcript sources (YouTube, Zoom, Teams, Whisper, etc.).
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class TranscriptAdapter(ABC):
    """
    Abstract base class for all transcript adapters.

    Each adapter is responsible for converting a specific transcript format
    into an LLM-ready string representation.
    """

    @abstractmethod
    def can_handle(self, transcript: Dict[str, Any]) -> bool:
        """
        Quick check whether this adapter can parse the input.

        Args:
            transcript: Dictionary containing transcript data

        Returns:
            True if this adapter can handle the transcript format, False otherwise
        """
        ...

    @abstractmethod
    def to_llm_string(
        self,
        transcript: Dict[str, Any],
        *,
        include_metadata: bool = True,
        line_separator: str = "\n",
        compact: bool = False
    ) -> str:
        """
        Convert transcript JSON to LLM-ready string.

        Args:
            transcript: Dictionary containing transcript data
            include_metadata: Whether to include metadata header
            line_separator: String to join lines (default: newline)
            compact: If True, join paragraphs with spaces instead of newlines

        Returns:
            A formatted string ready for LLM consumption

        Raises:
            ValueError: If transcript is invalid or cannot be processed
        """
        ...
